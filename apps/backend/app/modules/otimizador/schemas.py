"""Schemas de entrada e saída da API REST do módulo Otimizador.

Estes schemas validam automaticamente os dados que chegam e saem dos endpoints,
usando o Pydantic. Se um campo obrigatório estiver faltando ou com tipo errado,
a API retorna 422 automaticamente com a mensagem de erro.
"""

from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field, field_validator

from app.modules.otimizador.solver_utils import DEFAULT_SOLVER, normalize_solver_choice


class OptimizationCreateRequest(BaseModel):
    """Corpo da requisição para criar uma nova otimização (POST /otimizacoes).

    Campos
    ------
    scenario_id : str
        ID do cenário que contém os parâmetros (LGD, taxa_uso, etc.) e o dataset.
    user_id : str, opcional
        ID do usuário que está solicitando. Se omitido, usa o usuário autenticado.
    solver : str, opcional
        Otimizador usado no processamento: dantzig_wolfe (padrão) ou highs.
    """

    scenario_id: int
    user_id: Optional[str] = None
    solver: str = Field(
        DEFAULT_SOLVER,
        description="Otimizador: dantzig_wolfe (padrão) ou highs/scipy_highs.",
    )

    @field_validator("solver")
    @classmethod
    def validate_solver(cls, value: str) -> str:
        return normalize_solver_choice(value)


class OptimizationCompareRequest(BaseModel):
    """Corpo da requisição para comparar DW e HiGHS no mesmo cenário."""

    scenario_id: int
    include_client_results: bool = Field(
        True,
        description="Inclui as soluções por cliente dos dois solvers e os deltas por token.",
    )
    max_client_results: Optional[int] = Field(
        None,
        ge=1,
        description="Limita a quantidade de clientes retornados quando include_client_results=true.",
    )


class SolverComparisonResult(BaseModel):
    solver: str
    solver_name: str
    objective_value: float
    objective_function_value: float
    objective_function_value_current_bank: Optional[float] = None
    objective_function_value_current_bank_eligible: Optional[float] = None
    objective_function_value_current_bank_all_clients: Optional[float] = None
    objective_function_value_final_solution: Optional[float] = None
    execution_time_ms: float
    feasible: bool
    volume_total: float
    approved_clients: int
    client_count: int
    metadata: Dict[str, Any]
    client_results: Optional[List[Dict[str, Any]]] = None


class ClientLimitComparison(BaseModel):
    token: str
    dantzig_wolfe_novo_limite: float
    highs_novo_limite: float
    delta_novo_limite: float
    dantzig_wolfe_decisao: Optional[str] = None
    highs_decisao: Optional[str] = None


class OptimizationCompareResponse(BaseModel):
    comparison_id: str
    created_at: str
    scenario_id: int
    dataset_id: int
    storage_path: Optional[str] = None
    solvers: Dict[str, SolverComparisonResult]
    comparison: Dict[str, Any]
    client_comparisons: Optional[List[ClientLimitComparison]] = None


class BenchmarkValidationRequest(BaseModel):
    """Corpo da requisicao para validar cenarios essenciais contra benchmark."""

    scenario_ids: Optional[List[str]] = Field(
        None,
        description="Filtra os cenarios essenciais por id. Se omitido, roda todos os cenarios padrao.",
    )
    objective_tolerance: Optional[float] = Field(
        None,
        ge=0.0,
        description="Tolerancia absoluta para comparacao da FO.",
    )


class BenchmarkScenarioValidationResult(BaseModel):
    scenario_id: str
    description: str
    dataset_path: str
    row_count: int
    status: str
    failed_checks: List[str]
    modeling_adjustments: List[str]
    parameters: Dict[str, Any]
    objective_tolerance: float
    benchmark: Dict[str, Any]
    solvers: Dict[str, Dict[str, Any]]
    comparison: Dict[str, Any]


class BenchmarkValidationResponse(BaseModel):
    validation_id: str
    created_at: str
    storage_path: Optional[str] = None
    status: str
    total_scenarios: int
    passed_scenarios: int
    failed_scenarios: int
    scenarios: List[BenchmarkScenarioValidationResult]


class OptimizationRunResponse(BaseModel):
    """Resposta completa de uma otimização (GET /otimizacoes/{run_id}).

    Campos
    ------
    run_id : str
        ID interno do registro de execução no banco de dados.
    job_id : str
        ID único da tarefa (UUID), usado para rastrear no Celery e no banco.
    scenario_id, dataset_id : int
        IDs dos recursos associados.
    status : str
        Status atual: PENDING → QUEUED → VALIDATING_DATASET → RUNNING_OPTIMIZATION
        → SAVING_RESULTS → COMPLETED, ou FAILED, ou CANCELED.
    solver_name : str, opcional
        Nome do algoritmo usado (ex: "deterministic_mvp_solver"). Preenchido ao completar.
    objective_value : float, opcional
        Soma das rentabilidades esperadas da carteira ótima (R$). Preenchido ao completar.
    error_message : str, opcional
        Mensagem de erro, preenchida apenas se status == FAILED.
    metadata : dict
        Informações adicionais do solver (número de linhas processadas, iterações DW etc.).
    """

    run_id: str
    job_id: str
    scenario_id: int
    dataset_id: int
    status: str
    solver_name: Optional[str] = None
    objective_value: Optional[float] = None
    objective_function_value: Optional[float] = None
    objective_function_value_current_bank: Optional[float] = None
    objective_function_value_current_bank_eligible: Optional[float] = None
    objective_function_value_current_bank_all_clients: Optional[float] = None
    objective_function_value_final_solution: Optional[float] = None
    requested_solver: Optional[str] = None
    execution_time_ms: Optional[float] = None
    feasible: Optional[bool] = None
    error_message: Optional[str] = None
    # False enquanto a tabela de resultados por-cliente ainda está sendo gravada
    # (a run já pode estar COMPLETED com sumário/métricas disponíveis).
    results_ready: bool = False
    metadata: Dict[str, Any]


class OptimizationStatusResponse(BaseModel):
    """Resposta resumida de status (GET /otimizacoes/{run_id}/status).

    Mais leve que OptimizationRunResponse — retorna apenas o essencial para polling.
    """

    run_id: str
    job_id: str
    status: str
    error_message: Optional[str] = None
    results_ready: bool = False


class RetryResponse(BaseModel):
    """Resposta do endpoint de reprocessamento (POST /otimizacoes/{run_id}/retry).

    Retorna o celery_task_id para que o cliente possa monitorar a nova execução.
    """

    run_id: str
    job_id: str
    status: str
    celery_task_id: str
