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

            rows = [
                simulation_repository.dataset_row_to_dict(row)
                for row in simulation_repository.get_all_dataset_rows(db, scenario.dataset_id)
            ]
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

            output = run_dw_solver(dataset_rows=rows, parameters=parameters)

            optimization_repository.set_status(
                db,
                run,
                "SAVING_RESULTS",
                "Saving optimization results.",
            )

            from app.modules.resultados.repository import results_repository
            from app.workers.results_worker import materialize_simulation_completed

            results_repository.replace_client_results(
                db=db,
                run_id=run.id,
                results=output.client_results,
            )

            simulation_metrics = calculate_aggregate_metrics(
                rows,
                output.client_results,
                lgd=scenario.lgd,
                taxa_uso=scenario.taxa_uso,
                tempo_medio_meses=22,
            )
            simulation_repository.save_simulation_metrics(
                db,
                run_id=run.id,
                scenario_id=scenario.id,
                **simulation_metrics,
            )
            for dimension, data in calculate_distributions(
                rows,
                output.client_results,
                lgd=scenario.lgd,
                taxa_uso=scenario.taxa_uso,
                tempo_medio_meses=22,
            ).items():
                simulation_repository.save_distribution_metrics(
                    db,
                    run_id=run.id,
                    scenario_id=scenario.id,
                    dimension=dimension,
                    data=data,
                )
            simulation_repository.save_distribution_metrics(
                db,
                run_id=run.id,
                scenario_id=scenario.id,
                dimension="risk_return",
                data=calculate_risk_return_points(
                    rows,
                    output.client_results,
                    lgd=scenario.lgd,
                    taxa_uso=scenario.taxa_uso,
                    tempo_medio_meses=22,
                ),
            )
            simulation_repository.save_cluster_metrics(
                db,
                run_id=run.id,
                scenario_id=scenario.id,
                clusters=calculate_cluster_impact(rows, output.client_results),
            )

            completed = optimization_repository.mark_completed(
                db=db,
                run=run,
                solver_name=output.solver_name,
                objective_value=output.objective_value,
                metadata=output.metadata,
            )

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
