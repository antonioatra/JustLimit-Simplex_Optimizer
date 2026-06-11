"""Validação vetorizada de dataset (.csv ou .parquet) via DuckDB.

Produz as MESMAS contagens e tipos de mensagem que a validação linha-a-linha de
`csv_parser`, numa única passada sobre o arquivo. As colunas obrigatórias são
lidas como texto para uniformizar csv/parquet e reproduzir a tolerância a vírgula
decimal e o tratamento de brancos.
"""

from pathlib import Path

import duckdb

from app.shared.csv_parser import (
    BINARY_COLUMNS,
    DEFAULT_MAX_STORED_ISSUES,
    NON_NEGATIVE_COLUMNS,
    REQUIRED_COLUMNS,
    ParseResult,
)
from app.shared.dataset_reader import _validar_identificador

_BRANCOS = ("", "null", "none", "nan")

# Colunas realmente referenciadas pelas condições de validação (_validar). As demais
# colunas obrigatórias só precisam existir — isso já é checado por ``ausentes`` antes
# da varredura. Projetar/castar só estas (9 de 17) evita ler e converter colunas que
# nenhuma regra usa — ganho grande no parquet columnar, com resultado idêntico.
_COLUNAS_VALIDADAS = [
    c
    for c in REQUIRED_COLUMNS
    if c in ({"safra_ref_uso", "token", "pd_produto"} | set(NON_NEGATIVE_COLUMNS) | set(BINARY_COLUMNS))
]


def _expr_branco(coluna: str) -> str:
    """SQL: verdadeiro quando a coluna é branco (NULL ou texto-strip-lower vazio/nulo)."""
    return f"({coluna} IS NULL OR lower(trim({coluna})) IN ('', 'null', 'none', 'nan'))"


def _expr_nao_numerico(coluna: str) -> str:
    """SQL: verdadeiro quando o valor não-branco não converte para número."""
    return (
        f"(NOT {_expr_branco(coluna)} "
        f"AND TRY_CAST(replace({coluna}, ',', '.') AS DOUBLE) IS NULL)"
    )


def _expr_float(coluna: str) -> str:
    return f"TRY_CAST(replace({coluna}, ',', '.') AS DOUBLE)"


def _relacao(conexao: duckdb.DuckDBPyConnection, caminho: Path) -> str:
    """Expressão de leitura (csv ou parquet) com o caminho como parâmetro vinculado."""
    if caminho.suffix.lower() == ".parquet":
        return "read_parquet(?)"
    return "read_csv(?, header = true, all_varchar = true)"


def _colunas_presentes(conexao: duckdb.DuckDBPyConnection, relacao: str, caminho: Path) -> set:
    descricao = conexao.execute(f"DESCRIBE SELECT * FROM {relacao}", [str(caminho)]).fetchall()
    return {linha[0] for linha in descricao}


def validar_dataset(caminho: str) -> ParseResult:
    for coluna in REQUIRED_COLUMNS:
        _validar_identificador(coluna)

    resultado = ParseResult(max_stored_issues=DEFAULT_MAX_STORED_ISSUES)
    p = Path(caminho)
    conexao = duckdb.connect()
    try:
        relacao = _relacao(conexao, p)
        try:
            presentes = _colunas_presentes(conexao, relacao, p)
        except duckdb.Error:
            resultado.add_error(0, "file", "Arquivo não é um CSV de texto UTF-8 válido.")
            return resultado

        ausentes = [c for c in REQUIRED_COLUMNS if c not in presentes]
        if ausentes:
            for coluna in ausentes:
                resultado.add_error(0, coluna, "Required column is missing.")
            return resultado

        projecao = ", ".join(f'CAST("{c}" AS VARCHAR) AS {c}' for c in _COLUNAS_VALIDADAS)
        # ``fonte`` (sem row_idx) serve à contagem — sem window functions, que eram o
        # gargalo em 14,5M linhas. ``base`` (com row_idx) só é usado nas amostras de
        # erro, executadas sob demanda quando há falhas.
        fonte = f"SELECT {projecao} FROM {relacao}"
        base = f"SELECT row_number() OVER () AS row_idx, {projecao} FROM {relacao}"
        try:
            _validar(conexao, fonte, base, str(p), resultado)
        except duckdb.Error:
            resultado.errors.clear()
            resultado.warnings.clear()
            resultado.error_count = 0
            resultado.warning_count = 0
            resultado.row_count = 0
            resultado.add_error(0, "file", "Arquivo não é um CSV de texto UTF-8 válido.")
            return resultado
    finally:
        conexao.close()

    return resultado


def _validar(
    conexao: duckdb.DuckDBPyConnection,
    fonte: str,
    base: str,
    caminho: str,
    resultado: ParseResult,
) -> None:
    """Conta violações numa única passada (sem window functions) e só monta as
    amostras de ``row_idx`` para as condições que de fato falharam.

    ``fonte`` projeta as colunas validadas como VARCHAR (sem row_idx); ``base`` é
    igual mas inclui ``row_idx`` (row_number) e só entra nas amostras de erro.
    """
    condicoes = {
        ("pd_produto", "Value must be numeric."): _expr_nao_numerico("pd_produto"),
        ("pd_produto", "Value must be between 0 and 1."): (
            f"(NOT {_expr_nao_numerico('pd_produto')} "
            f"AND COALESCE({_expr_float('pd_produto')}, 0) NOT BETWEEN 0 AND 1)"
        ),
    }
    for coluna in NON_NEGATIVE_COLUMNS:
        condicoes[(coluna, "Value must be numeric.")] = _expr_nao_numerico(coluna)
        condicoes[(coluna, "Value cannot be negative.")] = (
            f"(NOT {_expr_nao_numerico(coluna)} "
            f"AND COALESCE({_expr_float(coluna)}, 0) < 0)"
        )
    for coluna in BINARY_COLUMNS:
        condicoes[(coluna, "Value must be 0 or 1.")] = (
            f"(NOT {_expr_branco(coluna)} AND ("
            f"{_expr_float(coluna)} IS NULL "
            f"OR CAST(trunc({_expr_float(coluna)}) AS BIGINT) NOT IN (0, 1)))"
        )
    condicoes[("token", "Token is required.")] = _expr_branco("token")

    # Duplicidade de token contada sem window: nº de linhas que NÃO são a 1ª
    # ocorrência de (safra, token) entre tokens não-brancos
    #   = (linhas não-brancas) − (pares (safra, token) distintos não-brancos).
    # Idêntico ao antigo row_number() OVER (PARTITION BY safra, token) > 1, porém
    # com um hash-aggregate em vez de ordenar/particionar 14,5M linhas.
    token_nao_branco = f"NOT {_expr_branco('token')}"
    dup_sql = (
        f"(COUNT(*) FILTER (WHERE {token_nao_branco})) "
        f"- (COUNT(DISTINCT (safra_ref_uso, token)) FILTER (WHERE {token_nao_branco}))"
    )

    selecoes = [
        f"COUNT(*) FILTER (WHERE {condicao}) AS c_{indice}"
        for indice, condicao in enumerate(condicoes.values())
    ]
    contagem_sql = (
        f"SELECT COUNT(*) AS total, {', '.join(selecoes)}, {dup_sql} AS c_dup "
        f"FROM ({fonte})"
    )
    contagens = conexao.execute(contagem_sql, [caminho]).fetchone()
    resultado.row_count = contagens[0]

    if resultado.row_count == 0:
        resultado.add_warning(0, "file", "CSV has no data rows.")
        return

    for indice, ((campo, mensagem), condicao) in enumerate(condicoes.items(), start=1):
        quantidade = contagens[indice]
        if not quantidade:
            continue
        amostra_sql = (
            f"SELECT row_idx FROM ({base}) WHERE {condicao} "
            f"ORDER BY row_idx LIMIT {DEFAULT_MAX_STORED_ISSUES}"
        )
        linhas = conexao.execute(amostra_sql, [caminho]).fetchall()
        for ordem in range(quantidade):
            row_idx = linhas[ordem][0] if ordem < len(linhas) else 0
            resultado.add_error(int(row_idx), campo, mensagem)

    quantidade_dup = contagens[-1]
    if quantidade_dup:
        pares_dup = (
            f"(row_number() OVER (PARTITION BY safra_ref_uso, token ORDER BY row_idx) > 1 "
            f"AND {token_nao_branco})"
        )
        amostra_sql = (
            f"SELECT row_idx FROM (SELECT *, {pares_dup} AS token_duplicado FROM ({base})) "
            f"WHERE token_duplicado ORDER BY row_idx LIMIT {DEFAULT_MAX_STORED_ISSUES}"
        )
        linhas = conexao.execute(amostra_sql, [caminho]).fetchall()
        for ordem in range(quantidade_dup):
            row_idx = linhas[ordem][0] if ordem < len(linhas) else 0
            resultado.add_error(int(row_idx), "token", "Duplicated token in the same safra.")
