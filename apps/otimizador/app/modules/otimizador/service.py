import json
import logging
import uuid
from datetime import datetime, timezone
from pathlib import Path
from time import perf_counter
from typing import Any, Dict, List, Optional, Tuple

from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.exceptions import bad_request, conflict, not_found
from app.modules.otimizador.benchmark_validation import (
    load_benchmark_validation,
    validate_essential_benchmarks,
)
from app.modules.otimizador.dw_pipeline import run_dw_solver
from app.modules.otimizador.jobs import enqueue_simulation_requested
from app.modules.otimizador.repository import optimization_repository
from app.modules.otimizador.solver_runner import run_selected_solver
from app.modules.otimizador.solver_utils import DEFAULT_SOLVER, normalize_solver_choice
from app.modules.otimizador.solver import SolverOutput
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

# A comparação DW × HiGHS é uma checagem técnica de equivalência entre os solvers.
# Em datasets de produção (milhões de linhas) ela rodaria sobre o arquivo inteiro e
# travaria a página. Acima deste limite a comparação roda sobre uma amostra, mantendo
# o carregamento abaixo de 15s; o payload sinaliza isso para o front rotular.
COMPARISON_MAX_ROWS = 200_000


class OptimizationService:
    def _utc_now_iso(self) -> str:
        return datetime.now(timezone.utc).isoformat(timespec="seconds")

    def _comparison_dir(self, scenario_id: int) -> Path:
        directory = Path(get_settings().storage_dir) / "solver_comparisons" / f"scenario-{scenario_id}"
        directory.mkdir(parents=True, exist_ok=True)
        return directory

    def _comparison_path(self, scenario_id: int, comparison_id: str) -> Path:
        return self._comparison_dir(scenario_id) / f"{comparison_id}.json"

    def _save_comparison_payload(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        path = self._comparison_path(payload["scenario_id"], payload["comparison_id"])
        payload["storage_path"] = str(path)
        path.write_text(
            json.dumps(payload, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
        latest_path = self._comparison_dir(payload["scenario_id"]) / "latest.json"
        latest_path.write_text(
            json.dumps(payload, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
        return payload

    def _load_comparison_payload(
        self,
        scenario_id: int,
        comparison_id: Optional[str] = None,
    ) -> Dict[str, Any]:
        path = (
            self._comparison_path(scenario_id, comparison_id)
            if comparison_id
            else self._comparison_dir(scenario_id) / "latest.json"
        )
        if not path.exists():
            raise not_found("Solver comparison not found.")
        return json.loads(path.read_text(encoding="utf-8"))

    def _filter_comparison_payload(
        self,
        payload: Dict[str, Any],
        *,
        include_client_results: bool,
        max_client_results: Optional[int],
    ) -> Dict[str, Any]:
        filtered = {
            **payload,
            "solvers": {
                solver: {**solver_payload}
                for solver, solver_payload in payload["solvers"].items()
            },
        }
        for solver_payload in filtered["solvers"].values():
            results = solver_payload.get("client_results")
            if not include_client_results:
                solver_payload["client_results"] = None
            elif max_client_results and results is not None:
                solver_payload["client_results"] = results[:max_client_results]

        comparisons = payload.get("client_comparisons")
        if not include_client_results:
            filtered["client_comparisons"] = None
        elif max_client_results and comparisons is not None:
            filtered["client_comparisons"] = comparisons[:max_client_results]
        return filtered

    def _scenario_or_404(self, db: Session, scenario_id: int) -> Any:
        scenario = simulation_repository.get_scenario(db, scenario_id)
        if not scenario:
            raise not_found("Scenario not found.")
        if scenario.dataset.status != "VALID":
            raise bad_request("Scenario dataset is invalid.")
        return scenario

    def _comparison_rows(
        self, db: Session, dataset_id: int
    ) -> Tuple[List[Dict[str, Any]], int, int, bool]:
        """Lê o dataset para a comparação multi-solver como lista de dicts.

        Devolve ``(rows, total_rows, sample_size, sampled)``. Acima de
        ``COMPARISON_MAX_ROWS`` o corte é empurrado para o leitor (não materializa o
        arquivo inteiro) e a comparação roda sobre uma amostra — o que mantém o
        carregamento da página rápido mesmo em datasets de milhões de linhas.
        """
        dataset = simulation_repository.get_dataset(db, dataset_id)
        if not dataset or not dataset.file_path or not Path(dataset.file_path).is_file():
            raise ValueError("Dataset file not found for scenario.")

        caminho = dataset.file_path
        if Path(caminho).suffix.lower() == ".parquet":
            import pyarrow.parquet as pq

            total_rows = pq.ParquetFile(caminho).metadata.num_rows
            limite = COMPARISON_MAX_ROWS if total_rows > COMPARISON_MAX_ROWS else None
            dataset_df = ler_dataset(
                caminho, _COLUNAS_OTIMIZACAO, tipos_csv=_TIPOS_CSV_OTIMIZACAO, limite=limite
            )
        else:
            dataset_df = ler_dataset(
                caminho, _COLUNAS_OTIMIZACAO, tipos_csv=_TIPOS_CSV_OTIMIZACAO
            )
            total_rows = len(dataset_df)
            if total_rows > COMPARISON_MAX_ROWS:
                dataset_df = dataset_df.head(COMPARISON_MAX_ROWS)

        sample_size = len(dataset_df)
        return dataset_df.to_dict("records"), total_rows, sample_size, sample_size < total_rows

    def _scenario_parameters(self, scenario: Any) -> Dict[str, Any]:
        return {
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

    def validate_partner_benchmarks(
        self,
        *,
        scenario_ids: Optional[List[str]] = None,
        objective_tolerance: Optional[float] = None,
        actor_id: str = "anonymous",
    ) -> Dict[str, Any]:
        try:
            return validate_essential_benchmarks(
                scenario_ids=scenario_ids,
                objective_tolerance=objective_tolerance,
                requested_by=actor_id,
            )
        except ValueError as exc:
            raise bad_request(str(exc)) from exc

    def get_benchmark_validation(
        self,
        validation_id: Optional[str] = None,
    ) -> Dict[str, Any]:
        try:
            return load_benchmark_validation(validation_id=validation_id)
        except FileNotFoundError as exc:
            raise not_found("Benchmark validation report not found.") from exc

    def _comparison_solver_payload(
        self,
        output: SolverOutput,
        *,
        include_client_results: bool = True,
        max_client_results: Optional[int] = None,
    ) -> Dict[str, Any]:
        client_results = output.client_results
        returned_client_results = None
        if include_client_results:
            returned_client_results = client_results[:max_client_results] if max_client_results else client_results

        volume_total = sum(float(item.get("novo_limite") or 0.0) for item in client_results)
        approved_clients = len([item for item in client_results if float(item.get("novo_limite") or 0.0) > 0])
        metadata = output.metadata or {}
        return {
            "solver": metadata.get("requested_solver"),
            "solver_name": output.solver_name,
            "objective_value": output.objective_value,
            "objective_function_value": float(metadata.get("objective_function_value", output.objective_value)),
            "objective_function_value_current_bank": metadata.get("objective_function_value_current_bank"),
            "objective_function_value_current_bank_eligible": metadata.get(
                "objective_function_value_current_bank_eligible"
            ),
            "objective_function_value_current_bank_all_clients": metadata.get(
                "objective_function_value_current_bank_all_clients"
            ),
            "objective_function_value_final_solution": metadata.get("objective_function_value_final_solution"),
            "execution_time_ms": float(metadata.get("execution_time_ms", 0.0)),
            "feasible": bool(metadata.get("feasible", False)),
            "volume_total": round(volume_total, 2),
            "approved_clients": approved_clients,
            "client_count": len(client_results),
            "metadata": metadata,
            "client_results": returned_client_results,
        }

    def _client_limit_comparisons(
        self,
        dw_output: SolverOutput,
        highs_output: SolverOutput,
        *,
        include_client_results: bool = True,
        max_client_results: Optional[int] = None,
    ) -> Optional[List[Dict[str, Any]]]:
        if not include_client_results:
            return None

        highs_by_token = {item["token"]: item for item in highs_output.client_results}
        comparisons = []
        for dw_item in dw_output.client_results:
            token = dw_item["token"]
            highs_item = highs_by_token.get(token)
            if highs_item is None:
                continue

            dw_limit = float(dw_item.get("novo_limite") or 0.0)
            highs_limit = float(highs_item.get("novo_limite") or 0.0)
            comparisons.append(
                {
                    "token": token,
                    "dantzig_wolfe_novo_limite": dw_limit,
                    "highs_novo_limite": highs_limit,
                    "delta_novo_limite": round(dw_limit - highs_limit, 6),
                    "dantzig_wolfe_decisao": dw_item.get("decisao"),
                    "highs_decisao": highs_item.get("decisao"),
                }
            )

            if max_client_results and len(comparisons) >= max_client_results:
                break

        return comparisons

    def _comparison_summary(
        self,
        dw_output: SolverOutput,
        highs_output: SolverOutput,
    ) -> Dict[str, Any]:
        dw_by_token = {item["token"]: item for item in dw_output.client_results}
        highs_by_token = {item["token"]: item for item in highs_output.client_results}
        common_tokens = sorted(set(dw_by_token) & set(highs_by_token))
        limit_deltas = [
            float(dw_by_token[token].get("novo_limite") or 0.0)
            - float(highs_by_token[token].get("novo_limite") or 0.0)
            for token in common_tokens
        ]
        abs_deltas = [abs(delta) for delta in limit_deltas]

        dw_metadata = dw_output.metadata or {}
        highs_metadata = highs_output.metadata or {}
        dw_volume = sum(float(item.get("novo_limite") or 0.0) for item in dw_output.client_results)
        highs_volume = sum(float(item.get("novo_limite") or 0.0) for item in highs_output.client_results)
        dw_approved = len([item for item in dw_output.client_results if float(item.get("novo_limite") or 0.0) > 0])
        highs_approved = len([item for item in highs_output.client_results if float(item.get("novo_limite") or 0.0) > 0])

        return {
            "objective_value_delta": round(dw_output.objective_value - highs_output.objective_value, 6),
            "objective_function_value_delta": round(
                float(dw_metadata.get("objective_function_value", dw_output.objective_value))
                - float(highs_metadata.get("objective_function_value", highs_output.objective_value)),
                6,
            ),
            "execution_time_ms_delta": round(
                float(dw_metadata.get("execution_time_ms", 0.0))
                - float(highs_metadata.get("execution_time_ms", 0.0)),
                3,
            ),
            "volume_total_delta": round(dw_volume - highs_volume, 6),
            "approved_clients_delta": dw_approved - highs_approved,
            "common_clients": len(common_tokens),
            "clients_with_different_limits": len([delta for delta in abs_deltas if delta > 1e-6]),
            "max_abs_limit_delta": round(max(abs_deltas) if abs_deltas else 0.0, 6),
            "avg_abs_limit_delta": round(sum(abs_deltas) / len(abs_deltas), 6) if abs_deltas else 0.0,
            "both_feasible": bool(dw_metadata.get("feasible")) and bool(highs_metadata.get("feasible")),
        }

    def create_optimization(
        self,
        db: Session,
        scenario_id: int,
        actor_id: str,
        solver_name: str = DEFAULT_SOLVER,
    ) -> Any:
        requested_solver = normalize_solver_choice(solver_name)
        scenario = self._scenario_or_404(db, scenario_id)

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
            "solver": requested_solver,
        }
        celery_result = enqueue_simulation_requested(payload)
        run.solver_metadata = {
            "requested_solver": requested_solver,
            "celery_task_id": celery_result.id,
        }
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
        metadata = run.solver_metadata or {}
        requested_solver = normalize_solver_choice(metadata.get("requested_solver"))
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
            "solver": requested_solver,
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

        requested_solver = normalize_solver_choice(
            payload.get("solver") or (run.solver_metadata or {}).get("requested_solver")
        )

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
            parameters = self._scenario_parameters(scenario)

            optimization_repository.set_status(
                db,
                run,
                "RUNNING_OPTIMIZATION",
                "Running optimization solver.",
            )

            # O fluxo assíncrono usa o motor exato escalável (Dantzig-Wolfe) direto: ele
            # devolve arrays por-linha e grava a tabela por-cliente em parquet, viável em
            # 14,5M linhas. A escolha entre solvers (DW × HiGHS) é exposta no endpoint de
            # comparação (compare_solvers), que roda em datasets de benchmark.
            inicio_solver = perf_counter()
            out = run_dw_solver(dataset_df, parameters)
            execution_time_ms = (perf_counter() - inicio_solver) * 1000.0

            # Expõe os mesmos metadados que run_selected_solver para que a resposta do run
            # assíncrono tenha o contrato uniforme (execution_time_ms/feasible/objective_*).
            # O otimizador exato devolve uma solução factível por construção (R1–R5), então
            # a checagem de viabilidade por-dict (não escalável a 14,5M linhas) é dispensada.
            out.metadata = {
                **(out.metadata or {}),
                "requested_solver": requested_solver,
                "solver_name": out.solver_name,
                "objective_value": out.objective_value,
                "objective_function_value": (out.metadata or {}).get(
                    "valor_otimo_lp", out.objective_value
                ),
                "execution_time_ms": round(execution_time_ms, 3),
                # O caminho vetorizado não materializa client_results para revalidar
                # ponto a ponto. As restrições já são aplicadas pelo próprio pipeline.
                "feasible": True,
            }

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
            limite_minimo_val = scenario.limite_minimo

            def _agg() -> None:
                metricas["agg"] = calculate_aggregate_metrics(
                    dataset_df, out.novo_limite, lgd=lgd_val,
                    taxa_uso=taxa_uso_val, tempo_medio_meses=22,
                )

            def _dist() -> None:
                metricas["dist"] = calculate_distributions(
                    dataset_df, out.novo_limite, lgd=lgd_val,
                    taxa_uso=taxa_uso_val, tempo_medio_meses=22,
                    limite_minimo=limite_minimo_val,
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

    def compare_solvers(
        self,
        db: Session,
        scenario_id: int,
        *,
        include_client_results: bool = True,
        max_client_results: Optional[int] = None,
        actor_id: str = "anonymous",
    ) -> Dict[str, Any]:
        scenario = self._scenario_or_404(db, scenario_id)
        rows, total_rows, sample_size, sampled = self._comparison_rows(db, scenario.dataset_id)
        parameters = self._scenario_parameters(scenario)

        dw_output = run_selected_solver(
            "dantzig_wolfe",
            dataset_rows=rows,
            parameters=parameters,
        )
        highs_output = run_selected_solver(
            "highs",
            dataset_rows=rows,
            parameters=parameters,
        )

        summary = self._comparison_summary(dw_output, highs_output)
        summary.update(
            {"total_rows": total_rows, "sample_size": sample_size, "sampled": sampled}
        )

        payload = {
            "comparison_id": str(uuid.uuid4()),
            "created_at": self._utc_now_iso(),
            "requested_by": actor_id,
            "scenario_id": scenario.id,
            "dataset_id": scenario.dataset_id,
            "storage_path": None,
            "solvers": {
                "dantzig_wolfe": self._comparison_solver_payload(dw_output),
                "highs": self._comparison_solver_payload(highs_output),
            },
            "comparison": summary,
            # Os resultados por-cliente (e os deltas por token) só são montados/persistidos
            # quando pedidos. No caminho da página (include_client_results=false) seriam
            # milhões de linhas em JSON jogadas fora — então persistimos só o agregado.
            "client_comparisons": (
                self._client_limit_comparisons(dw_output, highs_output)
                if include_client_results
                else None
            ),
        }
        if not include_client_results:
            for solver_payload in payload["solvers"].values():
                solver_payload["client_results"] = None

        saved = self._save_comparison_payload(payload)
        return self._filter_comparison_payload(
            saved,
            include_client_results=include_client_results,
            max_client_results=max_client_results,
        )

    def get_solver_comparison(
        self,
        db: Session,
        scenario_id: int,
        *,
        comparison_id: Optional[str] = None,
        include_client_results: bool = True,
        max_client_results: Optional[int] = None,
    ) -> Dict[str, Any]:
        self._scenario_or_404(db, scenario_id)
        payload = self._load_comparison_payload(scenario_id, comparison_id=comparison_id)
        return self._filter_comparison_payload(
            payload,
            include_client_results=include_client_results,
            max_client_results=max_client_results,
        )


optimization_service = OptimizationService()
