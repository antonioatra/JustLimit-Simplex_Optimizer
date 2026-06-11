from datetime import datetime, timezone
from typing import Any, Dict, Iterable, List, Optional, Tuple

from sqlalchemy import func, inspect, text
from sqlalchemy.orm import Session

from app.modules.resultados.models import (
    AuditLog,
    Export,
    MaterializedMetric,
    OptimizationClientResult,
)


def _iso_or_empty(value: Any) -> str:
    if value is None:
        return ""
    if hasattr(value, "isoformat"):
        return value.isoformat()
    return str(value)


def _iso_or_none(value: Any) -> Optional[str]:
    if value is None:
        return None
    if hasattr(value, "isoformat"):
        return value.isoformat()
    return str(value)


class ResultsRepository:
    def replace_client_results(
        self,
        db: Session,
        run_id: str,
        results: Iterable[Dict[str, Any]],
    ) -> None:
        db.query(OptimizationClientResult).filter(
            OptimizationClientResult.run_id == run_id
        ).delete(synchronize_session=False)

        for item in results:
            db.add(OptimizationClientResult(run_id=run_id, **item))

        db.commit()

    def list_client_results(
        self,
        db: Session,
        run_id: str,
        filters: Dict[str, Any],
        offset: int,
        limit: int,
    ) -> Tuple[List[OptimizationClientResult], int]:
        query = self._filtered_query(db, run_id, filters)
        total = query.count()
        items = (
            query.order_by(
                OptimizationClientResult.pd_produto.asc().nullslast(),
                OptimizationClientResult.token.asc(),
            )
            .offset(offset)
            .limit(limit)
            .all()
        )
        return items, total

    def list_all_client_results(
        self,
        db: Session,
        run_id: str,
    ) -> List[OptimizationClientResult]:
        return (
            db.query(OptimizationClientResult)
            .filter(OptimizationClientResult.run_id == run_id)
            .order_by(OptimizationClientResult.token.asc())
            .all()
        )

    def count_client_results(self, db: Session, run_id: str) -> int:
        return (
            db.query(OptimizationClientResult)
            .filter(OptimizationClientResult.run_id == run_id)
            .count()
        )

    def get_client_result(
        self,
        db: Session,
        run_id: str,
        token: str,
    ) -> Optional[OptimizationClientResult]:
        return (
            db.query(OptimizationClientResult)
            .filter(OptimizationClientResult.run_id == run_id)
            .filter(OptimizationClientResult.token == token)
            .first()
        )

    def list_history(self, db: Session, limit: int = 50) -> List[Dict[str, Any]]:
        if self._has_table(db, "optimization_runs"):
            rows = db.execute(
                text(
                    """
                    SELECT id, job_id, scenario_id, dataset_id, status,
                           objective_value, created_at, completed_at
                    FROM optimization_runs
                    ORDER BY created_at DESC
                    LIMIT :limit
                    """
                ),
                {"limit": limit},
            ).all()
            return [
                {
                    "run_id": row.id,
                    "job_id": row.job_id,
                    "scenario_id": row.scenario_id,
                    "dataset_id": row.dataset_id,
                    "status": row.status,
                    "objective_value": row.objective_value,
                    "created_at": _iso_or_empty(row.created_at),
                    "completed_at": _iso_or_none(row.completed_at),
                }
                for row in rows
            ]

        rows = (
            db.query(
                OptimizationClientResult.run_id.label("run_id"),
                func.max(OptimizationClientResult.created_at).label("created_at"),
            )
            .group_by(OptimizationClientResult.run_id)
            .order_by(func.max(OptimizationClientResult.created_at).desc())
            .limit(limit)
            .all()
        )
        return [
            {
                "run_id": row.run_id,
                "job_id": "",
                "scenario_id": "",
                "dataset_id": "",
                "status": "UNKNOWN",
                "objective_value": None,
                "created_at": _iso_or_empty(row.created_at),
                "completed_at": None,
            }
            for row in rows
        ]

    def get_history_item(self, db: Session, run_id: str) -> Optional[Dict[str, Any]]:
        if self._has_table(db, "optimization_runs"):
            row = db.execute(
                text(
                    """
                    SELECT id, job_id, scenario_id, dataset_id, status,
                           objective_value, created_at, completed_at
                    FROM optimization_runs
                    WHERE id = :run_id
                    """
                ),
                {"run_id": run_id},
            ).first()
            if row:
                return {
                    "run_id": row.id,
                    "job_id": row.job_id,
                    "scenario_id": row.scenario_id,
                    "dataset_id": row.dataset_id,
                    "status": row.status,
                    "objective_value": row.objective_value,
                    "created_at": _iso_or_empty(row.created_at),
                    "completed_at": _iso_or_none(row.completed_at),
                }

        latest = (
            db.query(func.max(OptimizationClientResult.created_at))
            .filter(OptimizationClientResult.run_id == run_id)
            .scalar()
        )
        if latest is None:
            return None
        return {
            "run_id": run_id,
            "job_id": "",
            "scenario_id": "",
            "dataset_id": "",
            "status": "UNKNOWN",
            "objective_value": None,
            "created_at": _iso_or_empty(latest),
            "completed_at": None,
        }

    def create_export(
        self,
        db: Session,
        run_id: str,
        job_id: str,
        export_type: str,
    ) -> Export:
        export = Export(
            run_id=run_id,
            job_id=job_id,
            export_type=export_type,
            status="QUEUED",
        )
        db.add(export)
        db.commit()
        db.refresh(export)
        return export

    def get_export(
        self,
        db: Session,
        export_id: str,
        run_id: Optional[str] = None,
    ) -> Optional[Export]:
        query = db.query(Export).filter(Export.id == export_id)
        if run_id is not None:
            query = query.filter(Export.run_id == run_id)
        return query.first()

    def mark_export_completed(
        self,
        db: Session,
        export: Export,
        storage_path: str,
    ) -> Export:
        export.status = "COMPLETED"
        export.storage_path = storage_path
        export.download_url = storage_path
        export.error_message = None
        export.completed_at = datetime.now(timezone.utc)
        db.add(export)
        db.commit()
        db.refresh(export)
        return export

    def mark_export_failed(
        self,
        db: Session,
        export: Export,
        error_message: str,
    ) -> Export:
        export.status = "FAILED"
        export.error_message = error_message
        export.completed_at = datetime.now(timezone.utc)
        db.add(export)
        db.commit()
        db.refresh(export)
        return export

    def create_audit(
        self,
        db: Session,
        event_type: str,
        actor_id: str = "system",
        run_id: Optional[str] = None,
        details: Optional[Dict[str, Any]] = None,
    ) -> AuditLog:
        log = AuditLog(
            run_id=run_id,
            event_type=event_type,
            actor_id=actor_id,
            details=details or {},
        )
        db.add(log)
        db.commit()
        db.refresh(log)
        return log

    def list_audit_logs(
        self,
        db: Session,
        run_id: Optional[str] = None,
        limit: int = 100,
    ) -> List[AuditLog]:
        query = db.query(AuditLog)
        if run_id:
            query = query.filter(AuditLog.run_id == run_id)
        return query.order_by(AuditLog.created_at.desc()).limit(limit).all()

    def replace_materialized_metrics(
        self,
        db: Session,
        run_id: str,
        metrics: Dict[str, float],
        dimension: Optional[str] = None,
    ) -> None:
        query = db.query(MaterializedMetric).filter(MaterializedMetric.run_id == run_id)
        if dimension is None:
            query = query.filter(MaterializedMetric.dimension.is_(None))
        else:
            query = query.filter(MaterializedMetric.dimension == dimension)
        query.delete(synchronize_session=False)

        for key, value in metrics.items():
            db.add(
                MaterializedMetric(
                    run_id=run_id,
                    metric_key=key,
                    metric_value=float(value or 0.0),
                    dimension=dimension,
                )
            )

        db.commit()

    def _filtered_query(
        self,
        db: Session,
        run_id: str,
        filters: Dict[str, Any],
    ):
        query = db.query(OptimizationClientResult).filter(
            OptimizationClientResult.run_id == run_id
        )

        if filters.get("search"):
            query = query.filter(
                OptimizationClientResult.token.ilike(f"%{filters['search']}%")
            )
        if filters.get("decil_risco"):
            query = query.filter(
                OptimizationClientResult.decil_risco == filters["decil_risco"]
            )
        if filters.get("perfil_risco"):
            query = query.filter(
                OptimizationClientResult.perfil_risco == filters["perfil_risco"]
            )
        if filters.get("safra"):
            query = query.filter(
                OptimizationClientResult.safra_ref_uso == filters["safra"]
            )
        if filters.get("variacao") == "aumento":
            query = query.filter(OptimizationClientResult.variacao_absoluta > 0)
        if filters.get("variacao") == "reducao":
            query = query.filter(OptimizationClientResult.variacao_absoluta < 0)
        if filters.get("variacao") == "manutencao":
            query = query.filter(OptimizationClientResult.variacao_absoluta == 0)
        if filters.get("score_min") is not None:
            query = query.filter(
                OptimizationClientResult.score_interno >= filters["score_min"]
            )
        if filters.get("score_max") is not None:
            query = query.filter(
                OptimizationClientResult.score_interno <= filters["score_max"]
            )
        if filters.get("pd_min") is not None:
            query = query.filter(OptimizationClientResult.pd_produto >= filters["pd_min"])
        if filters.get("pd_max") is not None:
            query = query.filter(OptimizationClientResult.pd_produto <= filters["pd_max"])
        if filters.get("renda_min") is not None:
            query = query.filter(
                OptimizationClientResult.renda_estimada >= filters["renda_min"]
            )
        if filters.get("renda_max") is not None:
            query = query.filter(
                OptimizationClientResult.renda_estimada <= filters["renda_max"]
            )

        return query

    def _has_table(self, db: Session, table_name: str) -> bool:
        return inspect(db.bind).has_table(table_name)


results_repository = ResultsRepository()
