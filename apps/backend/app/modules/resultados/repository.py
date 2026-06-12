from datetime import datetime, timezone
from typing import Any, Dict, List, Optional, Tuple

import pyarrow.compute as pc
from sqlalchemy import func, inspect, text
from sqlalchemy.orm import Session

from app.modules.otimizador.models import OptimizationRun
from app.modules.resultados.models import (
    AuditLog,
    Export,
    MaterializedMetric,
    OptimizationClientResult,
)
from app.shared.storage import (
    contar_resultados,
    get_resultado_token,
    ler_resultados_slice,
)


# Colunas do parquet de resultados consumidas pelo dashboard (sem run_id/raw_data).
_RESULT_COLUMNS = (
    "token",
    "safra_ref_uso",
    "score_interno",
    "pd_produto",
    "renda_estimada",
    "delta_capacidade_pagamento",
    "limite_atual",
    "novo_limite",
    "variacao_absoluta",
    "variacao_percentual",
    "decil_risco",
    "perfil_risco",
    "decisao",
    "receita_esperada",
    "perda_esperada",
    "rentabilidade_esperada",
)


def _split_filters(
    filters: Dict[str, Any],
) -> Tuple[Optional[pc.Expression], Dict[str, Any]]:
    """Separa filtros em pushdown (pyarrow) e residual (pós-filtro em memória).

    Igualdade (safra/decil/perfil), faixas (pd/renda/score) e variação
    (aumento/reducao/manutencao) viram expressões pyarrow. ``search`` (substring
    case-insensitive sobre o token) fica como residual.
    """
    expressoes: List[pc.Expression] = []

    if filters.get("decil_risco"):
        expressoes.append(pc.field("decil_risco") == filters["decil_risco"])
    if filters.get("perfil_risco"):
        expressoes.append(pc.field("perfil_risco") == filters["perfil_risco"])
    if filters.get("safra"):
        expressoes.append(pc.field("safra_ref_uso") == filters["safra"])
    if filters.get("variacao") == "aumento":
        expressoes.append(pc.field("variacao_absoluta") > 0)
    if filters.get("variacao") == "reducao":
        expressoes.append(pc.field("variacao_absoluta") < 0)
    if filters.get("variacao") == "manutencao":
        expressoes.append(pc.field("variacao_absoluta") == 0)
    if filters.get("score_min") is not None:
        expressoes.append(pc.field("score_interno") >= filters["score_min"])
    if filters.get("score_max") is not None:
        expressoes.append(pc.field("score_interno") <= filters["score_max"])
    if filters.get("pd_min") is not None:
        expressoes.append(pc.field("pd_produto") >= filters["pd_min"])
    if filters.get("pd_max") is not None:
        expressoes.append(pc.field("pd_produto") <= filters["pd_max"])
    if filters.get("renda_min") is not None:
        expressoes.append(pc.field("renda_estimada") >= filters["renda_min"])
    if filters.get("renda_max") is not None:
        expressoes.append(pc.field("renda_estimada") <= filters["renda_max"])

    pushdown: Optional[pc.Expression] = None
    for expr in expressoes:
        pushdown = expr if pushdown is None else (pushdown & expr)

    residual: Dict[str, Any] = {}
    if filters.get("search"):
        residual["search"] = str(filters["search"]).lower()

    return pushdown, residual


def _matches_residual(linha: Dict[str, Any], residual: Dict[str, Any]) -> bool:
    busca = residual.get("search")
    if busca:
        token = str(linha.get("token") or "")
        if busca not in token.lower():
            return False
    return True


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
    def results_prefix(self, db: Session, run_id: str) -> Optional[str]:
        run = (
            db.query(OptimizationRun)
            .filter(OptimizationRun.id == run_id)
            .first()
        )
        if run is None:
            return None
        return run.results_prefix

    def list_client_results(
        self,
        db: Session,
        run_id: str,
        filters: Dict[str, Any],
        offset: int,
        limit: int,
    ) -> Tuple[List[Dict[str, Any]], int]:
        prefix = self.results_prefix(db, run_id)
        if not prefix:
            return [], 0

        pushdown, residual = _split_filters(filters)

        if residual:
            # Lê tudo que passou no pushdown, aplica o pós-filtro e pagina em memória.
            tabela = ler_resultados_slice(
                prefix, 0, None, filtros=pushdown, colunas=_RESULT_COLUMNS
            )
            linhas = [r for r in tabela.to_pylist() if _matches_residual(r, residual)]
            total = len(linhas)
            return linhas[offset : offset + limit], total

        total = contar_resultados(prefix, filtros=pushdown)
        tabela = ler_resultados_slice(
            prefix, offset, limit, filtros=pushdown, colunas=_RESULT_COLUMNS
        )
        return tabela.to_pylist(), total

    def list_all_client_results(
        self,
        db: Session,
        run_id: str,
    ) -> List[Dict[str, Any]]:
        prefix = self.results_prefix(db, run_id)
        if not prefix:
            return []
        tabela = ler_resultados_slice(
            prefix, 0, None, colunas=_RESULT_COLUMNS
        )
        return tabela.to_pylist()

    def count_client_results(self, db: Session, run_id: str) -> int:
        prefix = self.results_prefix(db, run_id)
        if not prefix:
            return 0
        return contar_resultados(prefix)

    def get_client_result(
        self,
        db: Session,
        run_id: str,
        token: str,
    ) -> Optional[Dict[str, Any]]:
        prefix = self.results_prefix(db, run_id)
        if not prefix:
            return None
        row = get_resultado_token(prefix, token)
        if row is None:
            return None
        return {coluna: row.get(coluna) for coluna in _RESULT_COLUMNS}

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

    def _has_table(self, db: Session, table_name: str) -> bool:
        return inspect(db.bind).has_table(table_name)


results_repository = ResultsRepository()
