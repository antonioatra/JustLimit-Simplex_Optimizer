import json
from typing import Any, Dict, List, Optional

from sqlalchemy.orm import Session

from app.modules.simulacao.models import (
    ClusterMetrics,
    Dataset,
    DatasetRow,
    DatasetValidationIssue,
    DistributionMetrics,
    Scenario,
    SimulationMetrics,
)
from app.shared.enums import DatasetStatus


def save_dataset(
    db: Session,
    *,
    filename: str,
    row_count: int,
    error_count: int,
    warning_count: int,
) -> Dataset:
    status = DatasetStatus.VALID if error_count == 0 else DatasetStatus.INVALID
    dataset = Dataset(
        filename=filename,
        row_count=row_count,
        status=status,
        error_count=error_count,
        warning_count=warning_count,
    )
    db.add(dataset)
    db.flush()
    return dataset


def finalize_dataset(
    db: Session,
    dataset: Dataset,
    *,
    row_count: int,
    error_count: int,
    warning_count: int,
) -> Dataset:
    dataset.row_count = row_count
    dataset.error_count = error_count
    dataset.warning_count = warning_count
    dataset.status = DatasetStatus.VALID if error_count == 0 else DatasetStatus.INVALID
    db.flush()
    return dataset


def save_dataset_rows(
    db: Session,
    dataset_id: int,
    raw_rows: List[Dict[str, Any]],
    start_row_number: int = 1,
) -> None:
    def _to_float(v: Any) -> Optional[float]:
        try:
            return float(str(v).replace(",", ".")) if v not in (None, "", "null", "none", "nan") else None
        except (ValueError, TypeError):
            return None

    def _to_int(v: Any) -> Optional[int]:
        try:
            return int(float(str(v))) if v not in (None, "", "null", "none", "nan") else None
        except (ValueError, TypeError):
            return None

    rows = []
    for idx, raw in enumerate(raw_rows, start=start_row_number):
        row = DatasetRow(
            dataset_id=dataset_id,
            row_number=idx,
            safra_ref_uso=str(raw.get("safra_ref_uso") or "").strip() or None,
            score_interno=_to_int(raw.get("score_interno")),
            pd_produto=_to_float(raw.get("pd_produto")),
            score_generico_1=_to_int(raw.get("score_generico_1")),
            score_generico_2=_to_int(raw.get("score_generico_2")),
            capacidade_pagamento=_to_float(raw.get("capacidade_pagamento")),
            delta_capacidade_pagamento=_to_float(raw.get("delta_capacidade_pagamento")),
            flag_filtros=_to_int(raw.get("flag_filtros")),
            score_propensao_contrato=_to_float(raw.get("score_propensao_contrato")),
            score_credito_cross=_to_float(raw.get("score_credito_cross")),
            renda_estimada=_to_float(raw.get("renda_estimada")),
            fx_idade=str(raw.get("fx_idade") or "").strip() or None,
            limite_ofertado=_to_float(raw.get("limite_ofertado")),
            flag_contrato=_to_int(raw.get("flag_contrato")),
            flag_ativacao=_to_int(raw.get("flag_ativacao")),
            over30mob3=_to_float(raw.get("over30mob3")),
            token=str(raw.get("token") or "").strip() or None,
        )
        rows.append(row)

    db.bulk_save_objects(rows)


def save_validation_issues(
    db: Session,
    dataset_id: int,
    errors: List[Dict[str, Any]],
    warnings: List[Dict[str, Any]],
) -> None:
    issues = []
    for e in errors:
        issues.append(DatasetValidationIssue(
            dataset_id=dataset_id,
            issue_type="error",
            row_number=e.get("row", 0),
            field=e.get("field", ""),
            message=e.get("message", ""),
        ))
    for w in warnings:
        issues.append(DatasetValidationIssue(
            dataset_id=dataset_id,
            issue_type="warning",
            row_number=w.get("row", 0),
            field=w.get("field", ""),
            message=w.get("message", ""),
        ))
    db.bulk_save_objects(issues)


def get_dataset(db: Session, dataset_id: int) -> Optional[Dataset]:
    return db.query(Dataset).filter(Dataset.id == dataset_id).first()


def get_dataset_rows(
    db: Session,
    dataset_id: int,
    limit: int = 20,
    offset: int = 0,
) -> List[DatasetRow]:
    return (
        db.query(DatasetRow)
        .filter(DatasetRow.dataset_id == dataset_id)
        .order_by(DatasetRow.row_number)
        .offset(offset)
        .limit(limit)
        .all()
    )


def get_all_dataset_rows(db: Session, dataset_id: int) -> List[DatasetRow]:
    return (
        db.query(DatasetRow)
        .filter(DatasetRow.dataset_id == dataset_id)
        .order_by(DatasetRow.row_number)
        .all()
    )


def dataset_row_to_dict(row: DatasetRow) -> Dict[str, Any]:
    return {
        "safra_ref_uso": row.safra_ref_uso,
        "score_interno": row.score_interno,
        "pd_produto": row.pd_produto,
        "score_generico_1": row.score_generico_1,
        "score_generico_2": row.score_generico_2,
        "capacidade_pagamento": row.capacidade_pagamento,
        "delta_capacidade_pagamento": row.delta_capacidade_pagamento,
        "flag_filtros": row.flag_filtros,
        "score_propensao_contrato": row.score_propensao_contrato,
        "score_credito_cross": row.score_credito_cross,
        "renda_estimada": row.renda_estimada,
        "fx_idade": row.fx_idade,
        "limite_ofertado": row.limite_ofertado,
        "flag_contrato": row.flag_contrato,
        "flag_ativacao": row.flag_ativacao,
        "over30mob3": row.over30mob3,
        "token": row.token,
    }


def get_validation_issues(
    db: Session,
    dataset_id: int,
) -> List[DatasetValidationIssue]:
    return (
        db.query(DatasetValidationIssue)
        .filter(DatasetValidationIssue.dataset_id == dataset_id)
        .order_by(DatasetValidationIssue.issue_type, DatasetValidationIssue.row_number)
        .all()
    )


def save_scenario(db: Session, **kwargs: Any) -> Scenario:
    scenario = Scenario(**kwargs)
    db.add(scenario)
    db.flush()
    return scenario


def get_scenario(db: Session, scenario_id: int) -> Optional[Scenario]:
    return db.query(Scenario).filter(Scenario.id == scenario_id).first()


def save_simulation_metrics(db: Session, **kwargs: Any) -> SimulationMetrics:
    existing = get_simulation_metrics(db, kwargs["run_id"])
    if existing:
        for k, v in kwargs.items():
            setattr(existing, k, v)
        db.flush()
        return existing
    m = SimulationMetrics(**kwargs)
    db.add(m)
    db.flush()
    return m


def get_simulation_metrics(db: Session, run_id: str) -> Optional[SimulationMetrics]:
    return db.query(SimulationMetrics).filter(SimulationMetrics.run_id == run_id).first()


def save_distribution_metrics(
    db: Session,
    run_id: str,
    scenario_id: int,
    dimension: str,
    data: Any,
) -> DistributionMetrics:
    existing = (
        db.query(DistributionMetrics)
        .filter(DistributionMetrics.run_id == run_id, DistributionMetrics.dimension == dimension)
        .first()
    )
    payload = json.dumps(data)
    if existing:
        existing.data_json = payload
        db.flush()
        return existing
    dm = DistributionMetrics(
        run_id=run_id,
        scenario_id=scenario_id,
        dimension=dimension,
        data_json=payload,
    )
    db.add(dm)
    db.flush()
    return dm


def get_distribution_metrics(
    db: Session,
    run_id: str,
    dimension: str,
) -> Optional[DistributionMetrics]:
    return (
        db.query(DistributionMetrics)
        .filter(DistributionMetrics.run_id == run_id, DistributionMetrics.dimension == dimension)
        .first()
    )


def save_cluster_metrics(
    db: Session,
    run_id: str,
    scenario_id: int,
    clusters: List[Dict[str, Any]],
) -> None:
    db.query(ClusterMetrics).filter(ClusterMetrics.run_id == run_id).delete()
    for c in clusters:
        db.add(ClusterMetrics(
            run_id=run_id,
            scenario_id=scenario_id,
            decil=c["decil"],
            client_count=c["client_count"],
            limite_medio_atual=c["limite_medio_atual"],
            limite_medio_novo=c["limite_medio_novo"],
            variacao_percentual=c["variacao_percentual"],
            inadimplencia_media=c["inadimplencia_media"],
        ))
    db.flush()


def get_cluster_metrics(db: Session, run_id: str) -> List[ClusterMetrics]:
    return (
        db.query(ClusterMetrics)
        .filter(ClusterMetrics.run_id == run_id)
        .order_by(ClusterMetrics.decil)
        .all()
    )


class SimulationRepository:
    save_dataset = staticmethod(save_dataset)
    finalize_dataset = staticmethod(finalize_dataset)
    save_dataset_rows = staticmethod(save_dataset_rows)
    save_validation_issues = staticmethod(save_validation_issues)
    get_dataset = staticmethod(get_dataset)
    get_dataset_rows = staticmethod(get_dataset_rows)
    get_all_dataset_rows = staticmethod(get_all_dataset_rows)
    dataset_row_to_dict = staticmethod(dataset_row_to_dict)
    get_validation_issues = staticmethod(get_validation_issues)
    save_scenario = staticmethod(save_scenario)
    get_scenario = staticmethod(get_scenario)
    save_simulation_metrics = staticmethod(save_simulation_metrics)
    get_simulation_metrics = staticmethod(get_simulation_metrics)
    save_distribution_metrics = staticmethod(save_distribution_metrics)
    get_distribution_metrics = staticmethod(get_distribution_metrics)
    save_cluster_metrics = staticmethod(save_cluster_metrics)
    get_cluster_metrics = staticmethod(get_cluster_metrics)


simulation_repository = SimulationRepository()
