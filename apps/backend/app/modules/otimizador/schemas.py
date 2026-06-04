"""Schemas de entrada e saída da API REST do módulo Otimizador.

Estes schemas validam automaticamente os dados que chegam e saem dos endpoints,
usando o Pydantic. Se um campo obrigatório estiver faltando ou com tipo errado,
a API retorna 422 automaticamente com a mensagem de erro.
"""

from typing import Any, Dict, Optional

from pydantic import BaseModel


class OptimizationCreateRequest(BaseModel):
    """Corpo da requisição para criar uma nova otimização (POST /otimizacoes).

    Campos
    ------
    scenario_id : str
        ID do cenário que contém os parâmetros (LGD, taxa_uso, etc.) e o dataset.
    user_id : str, opcional
        ID do usuário que está solicitando. Se omitido, usa o usuário autenticado.
    """

    scenario_id: int
    user_id: Optional[str] = None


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
