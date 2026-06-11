import json
from typing import Any, Dict, List, Optional

from sqlalchemy.orm import Session

from app.core.exceptions import not_found
from app.modules.simulacao import repository as repo
from app.modules.simulacao.schemas import (
    ClusterImpactResponse,
    ComparisonResponse,
    DatasetPreviewResponse,
    DatasetRowPreview,
    DatasetUploadResponse,
    DatasetValidationResponse,
    DecilImpact,
    DistributionBucket,
    DistributionResponse,
    RiskReturnCurveResponse,
    RiskReturnPoint,
    ScenarioResponse,
    SimulationParametersInput,
    SimulationSummaryResponse,
    SummaryCard,
    ValidationIssue,
    BaselineMetrics,
    OptimizedMetrics,
)
import shutil
from pathlib import Path
from typing import BinaryIO, Union

import duckdb

from app.core.config import get_settings
from app.modules.simulacao.validators import assert_dataset_valid
from app.shared.dataset_validation import validar_dataset
from app.shared.money import round_money


def upload_dataset(
    db: Session,
    source: Union[bytes, bytearray, BinaryIO],
    filename: str,
) -> DatasetUploadResponse:
    """Salva o arquivo enviado no storage e valida-o de forma vetorizada.

    O arquivo passa a ser a fonte da verdade: não materializamos linhas no banco.
    ``source`` pode ser bytes crus (chamadores em memória/testes) ou um stream
    binário com ``read``.
    """
    ext = Path(filename).suffix.lower()
    if ext not in {".csv", ".parquet"}:
        dataset = repo.save_dataset(
            db, filename=filename, row_count=0, error_count=1, warning_count=0
        )
        repo.save_validation_issues(
            db,
            dataset.id,
            [{"row": 0, "field": "file", "message": "Extensão não suportada. Use .csv ou .parquet."}],
            [],
        )
        db.commit()
        db.refresh(dataset)
        return DatasetUploadResponse.model_validate(dataset)

    dataset = repo.save_dataset(db, filename=filename, row_count=0, error_count=0, warning_count=0)

    diretorio = get_settings().storage_dir / "datasets"
    diretorio.mkdir(parents=True, exist_ok=True)
    caminho = diretorio / f"{dataset.id}{ext}"

    if isinstance(source, (bytes, bytearray)):
        caminho.write_bytes(bytes(source))
    else:
        # Escreve em streaming (blocos de 1 MB) direto no disco, sem carregar o
        # arquivo inteiro na RAM — evita o pico de memória (e swap) em uploads grandes.
        try:
            source.seek(0)
        except (AttributeError, OSError):
            pass
        with caminho.open("wb") as destino:
            shutil.copyfileobj(source, destino, length=1024 * 1024)
    dataset.file_path = str(caminho)

    result = validar_dataset(str(caminho))
    repo.finalize_dataset(
        db,
        dataset,
        row_count=result.row_count,
        error_count=result.error_count,
        warning_count=result.warning_count,
    )
    repo.save_validation_issues(db, dataset.id, result.errors, result.warnings)

    db.commit()
    db.refresh(dataset)
    return DatasetUploadResponse.model_validate(dataset)


def get_dataset_preview(
    db: Session,
    dataset_id: int,
    limit: int = 20,
    offset: int = 0,
) -> DatasetPreviewResponse:
    dataset = repo.get_dataset(db, dataset_id)
    if dataset is None:
        raise not_found("Dataset not found.")

    preview = _ler_preview(dataset.file_path, limit=limit, offset=offset)

    return DatasetPreviewResponse(
        dataset_id=dataset_id,
        total_rows=dataset.row_count,
        preview_rows=preview,
    )


_COLUNAS_PREVIEW = [
    "token",
    "safra_ref_uso",
    "score_interno",
    "pd_produto",
    "capacidade_pagamento",
    "delta_capacidade_pagamento",
    "renda_estimada",
    "limite_ofertado",
    "flag_filtros",
]


def _ler_preview(file_path: Optional[str], limit: int, offset: int) -> List[DatasetRowPreview]:
    if not file_path:
        return []

    leitor = "read_parquet(?)" if Path(file_path).suffix.lower() == ".parquet" else "read_csv(?, header = true)"
    projecao = ", ".join(f'CAST("{c}" AS VARCHAR) AS {c}' for c in _COLUNAS_PREVIEW)
    consulta = f"SELECT {projecao} FROM {leitor} LIMIT ? OFFSET ?"

    conexao = duckdb.connect()
    try:
        linhas = conexao.execute(consulta, [file_path, limit, offset]).fetchall()
    except duckdb.Error:
        raise not_found("Dataset file not found.")
    finally:
        conexao.close()

    def _f(v: Any) -> Optional[float]:
        if v is None:
            return None
        return float(str(v).replace(",", "."))

    def _i(v: Any) -> Optional[int]:
        if v is None:
            return None
        return int(float(str(v)))

    preview: List[DatasetRowPreview] = []
    for i, linha in enumerate(linhas):
        valores = dict(zip(_COLUNAS_PREVIEW, linha))
        preview.append(DatasetRowPreview(
            row_number=offset + i + 1,
            token=valores["token"],
            safra_ref_uso=valores["safra_ref_uso"],
            score_interno=_i(valores["score_interno"]),
            pd_produto=_f(valores["pd_produto"]),
            capacidade_pagamento=_f(valores["capacidade_pagamento"]),
            delta_capacidade_pagamento=_f(valores["delta_capacidade_pagamento"]),
            renda_estimada=_f(valores["renda_estimada"]),
            limite_ofertado=_f(valores["limite_ofertado"]),
            flag_filtros=_i(valores["flag_filtros"]),
        ))
    return preview


def get_dataset_validation(db: Session, dataset_id: int) -> DatasetValidationResponse:
    dataset = repo.get_dataset(db, dataset_id)
    if dataset is None:
        raise not_found("Dataset not found.")

    issues = repo.get_validation_issues(db, dataset_id)
    errors = [
        ValidationIssue(row=i.row_number, field=i.field, message=i.message, issue_type="error")
        for i in issues if i.issue_type == "error"
    ]
    warnings = [
        ValidationIssue(row=i.row_number, field=i.field, message=i.message, issue_type="warning")
        for i in issues if i.issue_type == "warning"
    ]

    return DatasetValidationResponse(
        dataset_id=dataset_id,
        status=dataset.status,
        error_count=dataset.error_count,
        warning_count=dataset.warning_count,
        errors=errors,
        warnings=warnings,
    )


def create_scenario(db: Session, params: SimulationParametersInput) -> ScenarioResponse:
    dataset = repo.get_dataset(db, params.dataset_id)
    assert_dataset_valid(dataset)

    scenario = repo.save_scenario(
        db,
        dataset_id=params.dataset_id,
        lgd=params.lgd,
        taxa_uso=params.taxa_uso,
        multiplo_limite=params.multiplo_limite,
        limite_minimo=params.limite_minimo,
        limite_maximo=params.limite_maximo,
        volume_max=params.volume_max,
        piso_operacionalizacao=params.piso_operacionalizacao,
        tolerancia_risco_fisico=params.tolerancia_risco_fisico,
        tolerancia_risco_financeiro=params.tolerancia_risco_financeiro,
    )
    db.commit()
    db.refresh(scenario)
    return ScenarioResponse.model_validate(scenario)


def get_scenario(db: Session, scenario_id: int) -> ScenarioResponse:
    scenario = repo.get_scenario(db, scenario_id)
    if scenario is None:
        raise not_found("Scenario not found.")
    return ScenarioResponse.model_validate(scenario)


def get_run_summary(db: Session, run_id: str) -> SimulationSummaryResponse:
    m = repo.get_simulation_metrics(db, run_id)
    if m is None:
        raise not_found(f"No metrics found for run {run_id}.")

    cards = [
        SummaryCard(label="Público elegível", value=m.publico_elegivel, unit="clientes"),
        SummaryCard(label="Limite total", value=round_money(m.limite_total), unit="R$",
                    delta=round_money(m.limite_total - m.baseline_limite_total)),
        SummaryCard(label="Limite médio", value=round_money(m.limite_medio_novo), unit="R$",
                    delta=round_money(m.limite_medio_novo - m.limite_medio_atual)),
        SummaryCard(label="Receita projetada", value=round_money(m.receita_projetada), unit="R$",
                    delta=round_money(m.receita_projetada - m.baseline_receita)),
        SummaryCard(label="Perda esperada", value=round_money(m.perda_esperada), unit="R$"),
        SummaryCard(label="Rentabilidade", value=round_money(m.rentabilidade_esperada), unit="R$"),
        SummaryCard(label="Inadimplência física", value=round(m.inadimplencia_fisica * 100, 2), unit="%",
                    delta=round((m.inadimplencia_fisica - m.baseline_inadimplencia_fisica) * 100, 2)),
        SummaryCard(label="Inadimplência financeira", value=round(m.inadimplencia_financeira * 100, 2), unit="%"),
    ]

    return SimulationSummaryResponse(run_id=run_id, scenario_id=m.scenario_id, cards=cards)


def get_run_comparison(db: Session, run_id: str) -> ComparisonResponse:
    m = repo.get_simulation_metrics(db, run_id)
    if m is None:
        raise not_found(f"No metrics found for run {run_id}.")

    baseline = BaselineMetrics(
        limite_total=round_money(m.baseline_limite_total),
        limite_medio=round_money(m.baseline_limite_medio),
        receita_projetada=round_money(m.baseline_receita),
        perda_esperada=round_money(m.baseline_perda),
        inadimplencia_fisica=m.baseline_inadimplencia_fisica,
        inadimplencia_financeira=m.baseline_inadimplencia_financeira,
    )
    optimized = OptimizedMetrics(
        publico_elegivel=m.publico_elegivel,
        limite_total=round_money(m.limite_total),
        limite_medio=round_money(m.limite_medio_novo),
        receita_projetada=round_money(m.receita_projetada),
        perda_esperada=round_money(m.perda_esperada),
        rentabilidade_esperada=round_money(m.rentabilidade_esperada),
        inadimplencia_fisica=m.inadimplencia_fisica,
        inadimplencia_financeira=m.inadimplencia_financeira,
    )

    return ComparisonResponse(
        run_id=run_id,
        baseline=baseline,
        optimized=optimized,
        delta_limite_total=round_money(m.limite_total - m.baseline_limite_total),
        delta_receita=round_money(m.receita_projetada - m.baseline_receita),
        delta_inadimplencia_fisica=round(m.inadimplencia_fisica - m.baseline_inadimplencia_fisica, 6),
    )


def get_run_distributions(
    db: Session,
    run_id: str,
    by: str = "renda",
) -> DistributionResponse:
    allowed = {"renda", "risco", "safra", "decisao", "limite_atual", "limite_novo"}
    if by not in allowed:
        from fastapi import HTTPException, status
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"'by' must be one of: {sorted(allowed)}",
        )

    dm = repo.get_distribution_metrics(db, run_id, by)
    if dm is None:
        raise not_found(f"No distribution metrics for run {run_id} dimension '{by}'.")

    raw: List[Dict] = json.loads(dm.data_json)
    buckets = [
        DistributionBucket(
            label=b["label"],
            count=b["count"],
            aprovados=b.get("aprovados", 0),
            limite_medio=round_money(b["limite_medio"]),
            receita=round_money(b["receita"]),
        )
        for b in raw
    ]
    return DistributionResponse(run_id=run_id, dimension=by, buckets=buckets)


def get_risk_return_curve(db: Session, run_id: str) -> RiskReturnCurveResponse:
    dm = repo.get_distribution_metrics(db, run_id, "risk_return")
    if dm is None:
        raise not_found(f"No risk-return data for run {run_id}.")

    raw: List[Dict] = json.loads(dm.data_json)
    points = [
        RiskReturnPoint(
            pd_medio=p["pd_medio"],
            rentabilidade=round_money(p["rentabilidade"]),
            decil=p["decil"],
            client_count=p["client_count"],
        )
        for p in raw
    ]
    return RiskReturnCurveResponse(run_id=run_id, points=points)


def get_cluster_impact(db: Session, run_id: str) -> ClusterImpactResponse:
    clusters = repo.get_cluster_metrics(db, run_id)
    if not clusters:
        raise not_found(f"No cluster metrics for run {run_id}.")

    def _cluster_sort_key(decil: str) -> int:
        try:
            return int(str(decil).lstrip("D"))
        except ValueError:
            return 0

    items = [
        DecilImpact(
            decil=c.decil,
            client_count=c.client_count,
            limite_medio_atual=round_money(c.limite_medio_atual),
            limite_medio_novo=round_money(c.limite_medio_novo),
            variacao_percentual=round(c.variacao_percentual, 4),
            inadimplencia_media=round(c.inadimplencia_media, 6),
        )
        for c in sorted(clusters, key=lambda item: _cluster_sort_key(item.decil))
    ]
    return ClusterImpactResponse(run_id=run_id, clusters=items)
