import logging
import re
import uuid
from pathlib import Path
from typing import Any, Dict, List, Optional

from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.exceptions import bad_request, not_found
from app.modules.otimizador.models import OptimizationRun
from app.modules.resultados.exporter import (
    iter_result_rows,
    write_results_csv,
    write_results_excel,
)
from app.modules.resultados.repository import results_repository
from app.modules.simulacao.repository import simulation_repository
from app.shared.csv_parser import REQUIRED_COLUMNS
from app.shared.dataset_reader import ler_dataset
from app.shared.pagination import page_response


def _normalizar_valor(valor: Any) -> Any:
    """Converte tipos numpy/pandas para Python nativo e NaN para None."""
    if valor is None:
        return None
    if isinstance(valor, float) and valor != valor:  # NaN
        return None
    item = getattr(valor, "item", None)
    if callable(item):
        try:
            convertido = valor.item()
        except (ValueError, TypeError):
            return valor
        if isinstance(convertido, float) and convertido != convertido:
            return None
        return convertido
    return valor


_SERIALIZE_FIELDS = (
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


class ResultsService:
    def serialize_client(self, item: Dict[str, Any]) -> Dict[str, Any]:
        dados = {campo: item.get(campo) for campo in _SERIALIZE_FIELDS}
        # token é string no contrato; o parquet pode trazê-lo como inteiro (datasets
        # com token numérico). Coage aqui para não quebrar a validação da resposta.
        if dados.get("token") is not None:
            dados["token"] = str(dados["token"])
        return dados

    def list_clients(
        self,
        db: Session,
        run_id: str,
        filters: Dict[str, Any],
        page: int,
        page_size: int,
    ) -> Dict[str, Any]:
        offset = (page - 1) * page_size
        items, total = results_repository.list_client_results(
            db=db,
            run_id=run_id,
            filters=filters,
            offset=offset,
            limit=page_size,
        )
        return page_response(
            items=[self.serialize_client(item) for item in items],
            page=page,
            page_size=page_size,
            total=total,
        )

    def get_client(
        self,
        db: Session,
        run_id: str,
        token: str,
        actor_id: str,
    ) -> Dict[str, Any]:
        item = results_repository.get_client_result(db, run_id, token)
        if not item:
            raise not_found("Client result not found.")

        results_repository.create_audit(
            db=db,
            event_type="CLIENT_DETAIL_VIEWED",
            actor_id=actor_id,
            run_id=run_id,
            details={"token": token},
        )

        response = self.serialize_client(item)
        response["raw_data"] = self._raw_data_do_dataset(db, run_id, token)
        return response

    def _raw_data_do_dataset(
        self,
        db: Session,
        run_id: str,
        token: str,
    ) -> Dict[str, Any]:
        """Lê a linha original do dataset (17 colunas) por token, como raw_data.

        O parquet de resultados não guarda os dados de origem; eles ficam no
        ``dataset.file_path`` do run. Devolve dict vazio se o arquivo ou a linha
        não existirem (a resposta segue válida com os campos de resultado).
        """
        run = db.query(OptimizationRun).filter(OptimizationRun.id == run_id).first()
        if run is None:
            return {}
        dataset = simulation_repository.get_dataset(db, run.dataset_id)
        if not dataset or not dataset.file_path or not Path(dataset.file_path).is_file():
            return {}

        df = ler_dataset(dataset.file_path, REQUIRED_COLUMNS)
        linha = df[df["token"].astype(str) == str(token)]
        if linha.empty:
            return {}
        registro = linha.iloc[0].to_dict()
        return {chave: _normalizar_valor(valor) for chave, valor in registro.items()}

    def history(self, db: Session, limit: int = 50) -> List[Dict[str, Any]]:
        return results_repository.list_history(db, limit=limit)

    def history_detail(self, db: Session, run_id: str) -> Dict[str, Any]:
        item = results_repository.get_history_item(db, run_id)
        if not item:
            raise not_found("Optimization run not found.")
        return item

    def request_export(
        self,
        db: Session,
        run_id: str,
        export_type: str,
        actor_id: str,
    ) -> Any:
        if export_type not in {"csv", "excel"}:
            raise bad_request("Invalid export type.")
        if results_repository.count_client_results(db, run_id) == 0:
            raise not_found("No results found for run.")

        export = results_repository.create_export(
            db=db,
            run_id=run_id,
            job_id=str(uuid.uuid4()),
            export_type=export_type,
        )
        payload = {
            "event_name": "export.requested",
            "run_id": run_id,
            "export_id": export.id,
            "export_type": export_type,
            "job_id": export.job_id,
            "user_id": actor_id,
        }

        dispatch_details: Dict[str, Any] = {"export_id": export.id}
        try:
            from app.workers.export_worker import process_export_requested

            celery_result = process_export_requested.apply_async((payload,), retry=False)
            dispatch_details["celery_task_id"] = celery_result.id
            dispatch_details["dispatch_mode"] = "celery"
        except Exception as exc:
            completed = self.process_export_requested(db=db, payload=payload)
            dispatch_details["dispatch_mode"] = "inline_fallback"
            dispatch_details["dispatch_error"] = str(exc)
            export = completed

        results_repository.create_audit(
            db=db,
            event_type="EXPORT_REQUESTED",
            actor_id=actor_id,
            run_id=run_id,
            details=dispatch_details,
        )
        return export

    def get_export(
        self,
        db: Session,
        export_id: str,
        run_id: Optional[str] = None,
    ) -> Any:
        export = results_repository.get_export(db, export_id, run_id=run_id)
        if not export:
            raise not_found("Export not found.")
        return export

    def process_export_requested(
        self,
        db: Session,
        payload: Dict[str, Any],
    ) -> Any:
        export = self.get_export(db, payload["export_id"])

        try:
            prefix = results_repository.results_prefix(db, export.run_id)
            settings = get_settings()
            extension = "csv" if export.export_type == "csv" else "xlsx"
            safe_run = re.sub(r"[^A-Za-z0-9_-]", "_", str(export.run_id))
            path = (
                Path(settings.storage_dir)
                / "exports"
                / f"{safe_run}-{export.id}.{extension}"
            )

            if export.export_type == "csv":
                # CSV: streaming por páginas do parquet (memória limitada).
                rows = iter_result_rows(prefix) if prefix else iter(())
                write_results_csv(path, rows)
            else:
                rows = results_repository.list_all_client_results(db, export.run_id)
                write_results_excel(path, rows)

            completed = results_repository.mark_export_completed(
                db=db,
                export=export,
                storage_path=str(path),
            )
            results_repository.create_audit(
                db=db,
                event_type="EXPORT_COMPLETED",
                actor_id="worker",
                run_id=export.run_id,
                details={"export_id": export.id, "storage_path": str(path)},
            )
            return completed
        except Exception:
            logging.getLogger(__name__).exception("Export %s falhou", export.id)
            results_repository.mark_export_failed(db, export, "Falha ao gerar o arquivo de exportação.")
            results_repository.create_audit(
                db=db,
                event_type="EXPORT_FAILED",
                actor_id="worker",
                run_id=export.run_id,
                details={"export_id": export.id},
            )
            raise

    def materialize_simulation_completed(
        self,
        db: Session,
        payload: Dict[str, Any],
    ) -> Dict[str, Any]:
        run_id = payload["run_id"]
        rows = results_repository.list_all_client_results(db, run_id)
        summary = self._compute_summary(rows)
        results_repository.replace_materialized_metrics(db, run_id, summary)
        results_repository.create_audit(
            db=db,
            event_type="OPTIMIZATION_COMPLETED",
            actor_id="worker",
            run_id=run_id,
            details={"metrics": summary},
        )
        return summary

    def list_audit_logs(
        self,
        db: Session,
        run_id: Optional[str] = None,
        limit: int = 100,
    ) -> List[Dict[str, Any]]:
        logs = results_repository.list_audit_logs(db, run_id=run_id, limit=limit)
        return [
            {
                "id": log.id,
                "run_id": log.run_id,
                "event_type": log.event_type,
                "actor_id": log.actor_id,
                "details": log.details,
                "created_at": log.created_at.isoformat(),
            }
            for log in logs
        ]

    def _compute_summary(self, rows: List[Dict[str, Any]]) -> Dict[str, float]:
        return {
            "clientes": float(len(rows)),
            "clientes_com_limite": float(
                len([row for row in rows if (row["novo_limite"] or 0) > 0])
            ),
            "limite_atual_total": sum(row["limite_atual"] for row in rows),
            "novo_limite_total": sum(row["novo_limite"] for row in rows),
            "variacao_total": sum(row["variacao_absoluta"] for row in rows),
            "receita_esperada_total": sum(row["receita_esperada"] for row in rows),
            "perda_esperada_total": sum(row["perda_esperada"] for row in rows),
            "rentabilidade_esperada_total": sum(
                row["rentabilidade_esperada"] for row in rows
            ),
        }


results_service = ResultsService()
