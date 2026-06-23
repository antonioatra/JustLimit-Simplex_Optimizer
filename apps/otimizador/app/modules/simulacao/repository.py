import json
from typing import Any, Dict, List, Optional

from sqlalchemy.orm import Session

from app.modules.simulacao.models import (
    ClusterMetrics,
    Dataset,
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
    file_path: Optional[str] = None,
) -> Dataset:
    status = DatasetStatus.VALID if error_count == 0 else DatasetStatus.INVALID
    dataset = Dataset(
        filename=filename,
        row_count=row_count,
        status=status,
        error_count=error_count,
        warning_count=warning_count,
        file_path=file_path,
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
    save_validation_issues = staticmethod(save_validation_issues)
    get_dataset = staticmethod(get_dataset)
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
