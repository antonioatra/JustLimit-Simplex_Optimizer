import logging
from pathlib import Path
from typing import Any, Dict

from sqlalchemy.orm import Session

from app.core.exceptions import bad_request, conflict, not_found
from app.modules.otimizador.jobs import enqueue_simulation_requested
from app.modules.otimizador.dw_pipeline import run_dw_solver
from app.modules.otimizador.repository import optimization_repository
from app.modules.simulacao.metrics import (
    calculate_aggregate_metrics,
    calculate_cluster_impact,
    calculate_distributions,
    calculate_risk_return_points,
)
from app.modules.simulacao.repository import simulation_repository
from app.shared.dataset_reader import ler_dataset


# Tipos fixos das 17 colunas obrigatórias do CSV. DOUBLE para numéricos contínuos,
# INTEGER para flags e scores inteiros, VARCHAR para safra/faixa de idade/token.
# Evita inferência errada em colunas potencialmente 100% em branco.
_TIPOS_CSV_VALIDACAO = {
    "safra_ref_uso": "VARCHAR",
    "score_interno": "INTEGER",
    "pd_produto": "DOUBLE",
    "score_generico_1": "INTEGER",
    "score_generico_2": "INTEGER",
    "capacidade_pagamento": "DOUBLE",
    "delta_capacidade_pagamento": "DOUBLE",
    "flag_filtros": "INTEGER",
    "score_propensao_contrato": "DOUBLE",
    "score_credito_cross": "DOUBLE",
    "renda_estimada": "DOUBLE",
    "fx_idade": "VARCHAR",
    "limite_ofertado": "DOUBLE",
    "flag_contrato": "INTEGER",
    "flag_ativacao": "INTEGER",
    "over30mob3": "DOUBLE",
    "token": "VARCHAR",
}

# Subconjunto que o caminho REST realmente consome (solver + métricas + tabela de
# resultados). Ler só estas colunas do arquivo evita carregar as demais (~6 colunas)
# sem efeito no resultado — a validação completa das 17 já ocorreu no upload.
_COLUNAS_OTIMIZACAO = [
    "safra_ref_uso",
    "score_interno",
    "pd_produto",
    "delta_capacidade_pagamento",
    "flag_filtros",
    "score_propensao_contrato",
    "renda_estimada",
    "limite_ofertado",
    "flag_contrato",
    "over30mob3",
    "token",
]
_TIPOS_CSV_OTIMIZACAO = {c: _TIPOS_CSV_VALIDACAO[c] for c in _COLUNAS_OTIMIZACAO}


class OptimizationService:
    def create_optimization(
        self,
        db: Session,
        scenario_id: int,
        actor_id: str,
    ) -> Any:
        scenario = simulation_repository.get_scenario(db, scenario_id)
        if not scenario:
            raise not_found("Scenario not found.")
        if scenario.dataset.status != "VALID":
            raise bad_request("Scenario dataset is invalid.")

        run = optimization_repository.create_run(
            db=db,
            scenario_id=scenario.id,
            dataset_id=scenario.dataset_id,
            user_id=actor_id,
        )

        payload = {
            "event_name": "simulation.requested",
            "job_id": run.job_id,
            "run_id": run.id,
            "scenario_id": scenario.id,
            "dataset_id": scenario.dataset_id,
            "user_id": actor_id,
        }
        celery_result = enqueue_simulation_requested(payload)
        run.solver_metadata = {"celery_task_id": celery_result.id}
        db.add(run)
        db.commit()
        db.refresh(run)

        return optimization_repository.set_status(
            db=db,
            run=run,
            status="QUEUED",
            message="Optimization task queued.",
        )

    def get_run_or_404(self, db: Session, run_id: str) -> Any:
        run = optimization_repository.get_run(db, run_id)
        if not run:
            raise not_found("Optimization run not found.")
        return run

    def get_status(self, db: Session, run_id: str) -> Any:
        return self.get_run_or_404(db, run_id)

    def cancel_run(self, db: Session, run_id: str, actor_id: str) -> Any:
        run = self.get_run_or_404(db, run_id)
        if run.status in {"COMPLETED", "FAILED", "CANCELED"}:
            raise conflict("Run is already finished.")
        return optimization_repository.set_status(
            db=db,
            run=run,
            status="CANCELED",
            message=f"Run canceled by {actor_id}.",
        )

    def retry_run(self, db: Session, run_id: str, actor_id: str) -> Dict[str, Any]:
        run = self.get_run_or_404(db, run_id)
        if run.status != "FAILED":
            raise conflict("Only failed runs can be retried.")

        run.error_message = None
        optimization_repository.set_status(
            db=db,
            run=run,
            status="QUEUED",
            message="Run queued for retry.",
        )

        payload = {
            "event_name": "simulation.requested",
            "job_id": run.job_id,
            "run_id": run.id,
            "scenario_id": run.scenario_id,
            "dataset_id": run.dataset_id,
            "user_id": actor_id,
            "retry": True,
        }
        celery_result = enqueue_simulation_requested(payload)
        run.solver_metadata = {
            **(run.solver_metadata or {}),
            "retry_celery_task_id": celery_result.id,
        }
        db.add(run)
        db.commit()
        db.refresh(run)

        return {"run": run, "celery_task_id": celery_result.id}

    def process_requested_simulation(
        self,
        db: Session,
        payload: Dict[str, Any],
    ) -> Any:
        run = self.get_run_or_404(db, payload["run_id"])
        if run.status == "CANCELED":
            return run

        scenario = simulation_repository.get_scenario(db, run.scenario_id)
        if not scenario:
            raise ValueError("Scenario not found for run.")

        try:
            optimization_repository.set_status(
                db,
                run,
                "VALIDATING_DATASET",
                "Validating dataset before solver execution.",
            )

            dataset = simulation_repository.get_dataset(db, scenario.dataset_id)
            if not dataset or not dataset.file_path or not Path(dataset.file_path).is_file():
                raise ValueError("Dataset file not found for scenario.")
            dataset_df = ler_dataset(
                dataset.file_path,
                _COLUNAS_OTIMIZACAO,
                tipos_csv=_TIPOS_CSV_OTIMIZACAO,
            )
            parameters = {
                "lgd": scenario.lgd,
                "taxa_uso": scenario.taxa_uso,
                "taxa_interchange": 0.0175,
                "tempo_medio_meses": 22,
                "multiplo_limite": scenario.multiplo_limite,
                "limite_minimo": scenario.limite_minimo,
                "limite_maximo": scenario.limite_maximo,
                "volume_max": scenario.volume_max,
                "piso_operacionalizacao": scenario.piso_operacionalizacao,
                "tolerancia_risco_fisico": scenario.tolerancia_risco_fisico,
                "tolerancia_risco_financeiro": scenario.tolerancia_risco_financeiro,
            }

            optimization_repository.set_status(
                db,
                run,
                "RUNNING_OPTIMIZATION",
                "Running optimization solver.",
            )

            out = run_dw_solver(dataset_df=dataset_df, parameters=parameters)

            optimization_repository.set_status(
                db,
                run,
                "SAVING_RESULTS",
                "Saving optimization results.",
            )

            import threading

            from app.core.celery_app import celery_app
            from app.modules.otimizador.dw_pipeline import construir_tabela_resultados
            from app.shared.storage import (
                caminho_resultados,
                escrever_resultados,
                remover_resultados,
            )
            from app.workers.results_worker import materialize_simulation_completed

            # As 4 métricas são independentes e só leem dataset_df + out. Calcula em
            # paralelo (numpy/pyarrow liberam o GIL) e só depois persiste — a sessão do
            # SQLAlchemy não é thread-safe, então as gravações ficam sequenciais.
            metricas: Dict[str, Any] = {}

            # Extrai os escalares do cenário ANTES das threads: acessar atributos do ORM
            # dentro da thread dispara lazy-load na sessão (não thread-safe).
            lgd_val = scenario.lgd
            taxa_uso_val = scenario.taxa_uso

            def _agg() -> None:
                metricas["agg"] = calculate_aggregate_metrics(
                    dataset_df, out.novo_limite, lgd=lgd_val,
                    taxa_uso=taxa_uso_val, tempo_medio_meses=22,
                )

            def _dist() -> None:
                metricas["dist"] = calculate_distributions(
                    dataset_df, out.novo_limite, lgd=lgd_val,
                    taxa_uso=taxa_uso_val, tempo_medio_meses=22,
                )

            def _rr() -> None:
                metricas["rr"] = calculate_risk_return_points(
                    dataset_df, out.novo_limite, lgd=lgd_val,
                    taxa_uso=taxa_uso_val, tempo_medio_meses=22, ordem=out.ordem,
                )

            def _cl() -> None:
                metricas["cl"] = calculate_cluster_impact(
                    dataset_df, out.novo_limite, ordem=out.ordem,
                )

            threads_metricas = [threading.Thread(target=f) for f in (_agg, _dist, _rr, _cl)]
            for th in threads_metricas:
                th.start()
            for th in threads_metricas:
                th.join()

            simulation_repository.save_simulation_metrics(
                db, run_id=run.id, scenario_id=scenario.id, **metricas["agg"],
            )
            for dimension, data in metricas["dist"].items():
                simulation_repository.save_distribution_metrics(
                    db, run_id=run.id, scenario_id=scenario.id,
                    dimension=dimension, data=data,
                )
            simulation_repository.save_distribution_metrics(
                db, run_id=run.id, scenario_id=scenario.id,
                dimension="risk_return", data=metricas["rr"],
            )
            simulation_repository.save_cluster_metrics(
                db, run_id=run.id, scenario_id=scenario.id, clusters=metricas["cl"],
            )

            # A run fica COMPLETED (sumário/cards/distribuições disponíveis) assim que as
            # métricas são salvas — com results_ready=False. A tabela por-cliente (14,5M
            # linhas) é gravada DEPOIS e, ao concluir, marca results_ready=True.
            caminho = caminho_resultados(run.id)
            run.results_prefix = caminho

            completed = optimization_repository.mark_completed(
                db=db,
                run=run,
                solver_name=out.solver_name,
                objective_value=out.objective_value,
                metadata=out.metadata,
            )

            # Síncrona em modo eager (testes); background (thread daemon) no fluxo real.
            # Usa sessão própria: a do request pode já estar fechada quando a thread roda.
            def _escrever_resultados() -> None:
                from app.core.database import SessionLocal

                remover_resultados(caminho)
                escrever_resultados(caminho, construir_tabela_resultados(dataset_df, out))
                sessao = SessionLocal()
                try:
                    optimization_repository.set_results_ready(sessao, run.id)
                finally:
                    sessao.close()

            def _escrever_em_background() -> None:
                # Em background, exceções não podem subir (a request já retornou). Loga
                # para não ficar com results_ready=False silenciosamente.
                try:
                    _escrever_resultados()
                except Exception:
                    logging.getLogger(__name__).exception(
                        "Falha ao gravar resultados por-cliente da run %s", run.id
                    )

            if celery_app.conf.task_always_eager:
                _escrever_resultados()  # propaga em testes/eager
            else:
                threading.Thread(target=_escrever_em_background, daemon=True).start()

            materialize_simulation_completed.delay(
                {
                    "event_name": "simulation.completed",
                    "job_id": run.job_id,
                    "run_id": run.id,
                }
            )
            return completed
        except Exception as exc:
            optimization_repository.mark_failed(
                db=db,
                run=run,
                error_code="OPTIMIZATION_ERROR",
                error_message=str(exc),
            )
            raise


optimization_service = OptimizationService()
