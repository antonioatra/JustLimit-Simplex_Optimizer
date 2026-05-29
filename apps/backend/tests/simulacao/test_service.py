"""Integration tests for app/modules/simulacao/service.py.

Each test function receives a fresh in-memory SQLite database via the `db`
fixture defined in conftest.py.
"""

import pytest
from fastapi import HTTPException

from app.modules.simulacao import repository as repo
from app.modules.simulacao import service
from app.modules.simulacao.schemas import SimulationParametersInput
from app.shared.enums import DatasetStatus
from tests.simulacao.helpers import default_row, make_csv


# --------------------------------------------------------------------------- #
# Database-population helpers
# --------------------------------------------------------------------------- #


def _create_valid_dataset(db):
    dataset = repo.save_dataset(db, filename="test.csv", row_count=2, error_count=0, warning_count=0)
    repo.save_dataset_rows(db, dataset.id, [
        {
            "token": "A", "pd_produto": 0.05, "limite_ofertado": 1000.0,
            "renda_estimada": 5000.0, "safra_ref_uso": "2024-01",
            "score_interno": 700, "score_generico_1": 600, "score_generico_2": 550,
            "capacidade_pagamento": 3000.0, "delta_capacidade_pagamento": 100.0,
            "flag_filtros": 0, "score_propensao_contrato": 0.8,
            "score_credito_cross": 0.7, "fx_idade": "25-35",
            "flag_contrato": 1, "flag_ativacao": 1, "over30mob3": 0.0,
        },
        {
            "token": "B", "pd_produto": 0.10, "limite_ofertado": 2000.0,
            "renda_estimada": 3000.0, "safra_ref_uso": "2024-01",
            "score_interno": 600, "score_generico_1": 500, "score_generico_2": 480,
            "capacidade_pagamento": 2000.0, "delta_capacidade_pagamento": 50.0,
            "flag_filtros": 0, "score_propensao_contrato": 0.6,
            "score_credito_cross": 0.5, "fx_idade": "35-45",
            "flag_contrato": 1, "flag_ativacao": 1, "over30mob3": 0.02,
        },
    ])
    db.commit()
    db.refresh(dataset)
    return dataset


def _create_scenario(db, dataset_id: int):
    scenario = repo.save_scenario(
        db,
        dataset_id=dataset_id,
        lgd=0.5,
        taxa_uso=0.3,
        multiplo_limite=50,
        limite_minimo=200.0,
        limite_maximo=25000.0,
        piso_operacionalizacao=None,
        tolerancia_risco_fisico=5,
        tolerancia_risco_financeiro=5,
    )
    db.commit()
    db.refresh(scenario)
    return scenario


def _create_metrics(db, run_id: int, scenario_id: int):
    m = repo.save_simulation_metrics(
        db,
        run_id=run_id,
        scenario_id=scenario_id,
        publico_elegivel=100,
        limite_total=1_000_000.0,
        limite_medio_atual=8000.0,
        limite_medio_novo=10000.0,
        receita_projetada=5250.0,
        perda_esperada=500.0,
        rentabilidade_esperada=4750.0,
        inadimplencia_fisica=0.05,
        inadimplencia_financeira=0.04,
        baseline_limite_total=800_000.0,
        baseline_limite_medio=8000.0,
        baseline_receita=4200.0,
        baseline_perda=400.0,
        baseline_inadimplencia_fisica=0.05,
        baseline_inadimplencia_financeira=0.04,
    )
    db.commit()
    return m


# --------------------------------------------------------------------------- #
# upload_dataset
# --------------------------------------------------------------------------- #


class TestUploadDataset:
    def test_valid_csv_returns_positive_dataset_id(self, db):
        result = service.upload_dataset(db, make_csv(default_row()), "test.csv")
        assert result.dataset_id > 0

    def test_valid_csv_status_is_valid(self, db):
        result = service.upload_dataset(db, make_csv(default_row()), "test.csv")
        assert result.status == DatasetStatus.VALID

    def test_valid_csv_row_count_matches(self, db):
        csv_bytes = make_csv(default_row(token="A"), default_row(token="B"))
        result = service.upload_dataset(db, csv_bytes, "two.csv")
        assert result.row_count == 2
        assert result.error_count == 0

    def test_invalid_csv_status_is_invalid(self, db):
        csv_bytes = make_csv(default_row(pd_produto="99"))  # pd > 1 → error
        result = service.upload_dataset(db, csv_bytes, "bad.csv")
        assert result.status == DatasetStatus.INVALID
        assert result.error_count > 0

    def test_filename_preserved_in_response(self, db):
        result = service.upload_dataset(db, make_csv(default_row()), "my_data.csv")
        assert result.filename == "my_data.csv"

    def test_upload_response_has_timestamps(self, db):
        result = service.upload_dataset(db, make_csv(default_row()), "test.csv")
        assert result.created_at is not None


# --------------------------------------------------------------------------- #
# get_dataset_preview
# --------------------------------------------------------------------------- #


class TestGetDatasetPreview:
    def test_returns_correct_dataset_id(self, db):
        dataset = _create_valid_dataset(db)
        result = service.get_dataset_preview(db, dataset.id)
        assert result.dataset_id == dataset.id

    def test_total_rows_matches_dataset(self, db):
        dataset = _create_valid_dataset(db)
        result = service.get_dataset_preview(db, dataset.id)
        assert result.total_rows == 2

    def test_preview_rows_returned(self, db):
        dataset = _create_valid_dataset(db)
        result = service.get_dataset_preview(db, dataset.id)
        assert len(result.preview_rows) == 2

    def test_limit_parameter_restricts_rows(self, db):
        dataset = _create_valid_dataset(db)
        result = service.get_dataset_preview(db, dataset.id, limit=1)
        assert len(result.preview_rows) == 1

    def test_nonexistent_dataset_raises_404(self, db):
        with pytest.raises(HTTPException) as exc_info:
            service.get_dataset_preview(db, 99999)
        assert exc_info.value.status_code == 404


# --------------------------------------------------------------------------- #
# get_dataset_validation
# --------------------------------------------------------------------------- #


class TestGetDatasetValidation:
    def test_valid_dataset_has_zero_errors(self, db):
        dataset = _create_valid_dataset(db)
        result = service.get_dataset_validation(db, dataset.id)
        assert result.error_count == 0
        assert result.errors == []

    def test_valid_dataset_status_is_valid(self, db):
        dataset = _create_valid_dataset(db)
        result = service.get_dataset_validation(db, dataset.id)
        assert result.status == DatasetStatus.VALID

    def test_invalid_dataset_reports_errors(self, db):
        csv_bytes = make_csv(default_row(pd_produto="1.5"))
        uploaded = service.upload_dataset(db, csv_bytes, "bad.csv")
        result = service.get_dataset_validation(db, uploaded.dataset_id)
        assert result.error_count > 0
        assert len(result.errors) > 0

    def test_nonexistent_dataset_raises_404(self, db):
        with pytest.raises(HTTPException) as exc_info:
            service.get_dataset_validation(db, 99999)
        assert exc_info.value.status_code == 404


# --------------------------------------------------------------------------- #
# create_scenario
# --------------------------------------------------------------------------- #


class TestCreateScenario:
    def _params(self, dataset_id: int, **overrides) -> SimulationParametersInput:
        base = dict(dataset_id=dataset_id, lgd=0.4, taxa_uso=0.25)
        base.update(overrides)
        return SimulationParametersInput(**base)

    def test_creates_scenario_with_correct_lgd(self, db):
        dataset = _create_valid_dataset(db)
        result = service.create_scenario(db, self._params(dataset.id, lgd=0.3))
        assert result.lgd == 0.3

    def test_creates_scenario_with_correct_taxa_uso(self, db):
        dataset = _create_valid_dataset(db)
        result = service.create_scenario(db, self._params(dataset.id, taxa_uso=0.2))
        assert result.taxa_uso == 0.2

    def test_created_scenario_has_positive_id(self, db):
        dataset = _create_valid_dataset(db)
        result = service.create_scenario(db, self._params(dataset.id))
        assert result.id > 0

    def test_invalid_dataset_status_raises_422(self, db):
        csv_bytes = make_csv(default_row(pd_produto="99"))
        uploaded = service.upload_dataset(db, csv_bytes, "bad.csv")
        with pytest.raises(HTTPException) as exc_info:
            service.create_scenario(db, self._params(uploaded.dataset_id))
        assert exc_info.value.status_code == 422

    def test_nonexistent_dataset_raises_404(self, db):
        with pytest.raises(HTTPException) as exc_info:
            service.create_scenario(db, self._params(99999))
        assert exc_info.value.status_code == 404


# --------------------------------------------------------------------------- #
# get_scenario
# --------------------------------------------------------------------------- #


class TestGetScenario:
    def test_returns_existing_scenario(self, db):
        dataset = _create_valid_dataset(db)
        scenario = _create_scenario(db, dataset.id)
        result = service.get_scenario(db, scenario.id)
        assert result.id == scenario.id
        assert result.dataset_id == dataset.id

    def test_scenario_fields_match(self, db):
        dataset = _create_valid_dataset(db)
        scenario = _create_scenario(db, dataset.id)
        result = service.get_scenario(db, scenario.id)
        assert result.lgd == 0.5
        assert result.taxa_uso == 0.3

    def test_nonexistent_scenario_raises_404(self, db):
        with pytest.raises(HTTPException) as exc_info:
            service.get_scenario(db, 99999)
        assert exc_info.value.status_code == 404


# --------------------------------------------------------------------------- #
# get_run_summary
# --------------------------------------------------------------------------- #


class TestGetRunSummary:
    def test_returns_eight_summary_cards(self, db):
        dataset = _create_valid_dataset(db)
        scenario = _create_scenario(db, dataset.id)
        _create_metrics(db, run_id=1, scenario_id=scenario.id)
        result = service.get_run_summary(db, 1)
        assert len(result.cards) == 8

    def test_publico_elegivel_card_value(self, db):
        dataset = _create_valid_dataset(db)
        scenario = _create_scenario(db, dataset.id)
        _create_metrics(db, run_id=1, scenario_id=scenario.id)
        result = service.get_run_summary(db, 1)
        card = next(c for c in result.cards if c.label == "Público elegível")
        assert card.value == 100

    def test_run_id_in_response(self, db):
        dataset = _create_valid_dataset(db)
        scenario = _create_scenario(db, dataset.id)
        _create_metrics(db, run_id=1, scenario_id=scenario.id)
        result = service.get_run_summary(db, 1)
        assert result.run_id == 1

    def test_nonexistent_run_raises_404(self, db):
        with pytest.raises(HTTPException) as exc_info:
            service.get_run_summary(db, 99999)
        assert exc_info.value.status_code == 404


# --------------------------------------------------------------------------- #
# get_run_comparison
# --------------------------------------------------------------------------- #


class TestGetRunComparison:
    def test_returns_comparison_with_run_id(self, db):
        dataset = _create_valid_dataset(db)
        scenario = _create_scenario(db, dataset.id)
        _create_metrics(db, run_id=1, scenario_id=scenario.id)
        result = service.get_run_comparison(db, 1)
        assert result.run_id == 1

    def test_delta_limite_total_is_correct(self, db):
        dataset = _create_valid_dataset(db)
        scenario = _create_scenario(db, dataset.id)
        _create_metrics(db, run_id=1, scenario_id=scenario.id)
        result = service.get_run_comparison(db, 1)
        # 1_000_000 - 800_000 = 200_000 (rounded to 2 decimal places)
        assert result.delta_limite_total == round(1_000_000.0 - 800_000.0, 2)

    def test_baseline_and_optimized_present(self, db):
        dataset = _create_valid_dataset(db)
        scenario = _create_scenario(db, dataset.id)
        _create_metrics(db, run_id=1, scenario_id=scenario.id)
        result = service.get_run_comparison(db, 1)
        assert result.baseline is not None
        assert result.optimized is not None

    def test_nonexistent_run_raises_404(self, db):
        with pytest.raises(HTTPException) as exc_info:
            service.get_run_comparison(db, 99999)
        assert exc_info.value.status_code == 404


# --------------------------------------------------------------------------- #
# get_run_distributions
# --------------------------------------------------------------------------- #


class TestGetRunDistributions:
    def _seed(self, db, run_id: int = 1, dimension: str = "risco"):
        dataset = _create_valid_dataset(db)
        scenario = _create_scenario(db, dataset.id)
        data = [{"label": "Baixo", "count": 5, "limite_medio": 1000.0, "receita": 50.0}]
        repo.save_distribution_metrics(db, run_id=run_id, scenario_id=scenario.id, dimension=dimension, data=data)
        db.commit()

    def test_returns_distribution_response(self, db):
        self._seed(db, run_id=1, dimension="risco")
        result = service.get_run_distributions(db, 1, by="risco")
        assert result.run_id == 1
        assert result.dimension == "risco"

    def test_buckets_populated(self, db):
        self._seed(db, run_id=1, dimension="risco")
        result = service.get_run_distributions(db, 1, by="risco")
        assert len(result.buckets) == 1
        assert result.buckets[0].label == "Baixo"

    def test_invalid_dimension_raises_400(self, db):
        with pytest.raises(HTTPException) as exc_info:
            service.get_run_distributions(db, 1, by="invalido")
        assert exc_info.value.status_code == 400

    def test_nonexistent_run_raises_404(self, db):
        with pytest.raises(HTTPException) as exc_info:
            service.get_run_distributions(db, 99999, by="renda")
        assert exc_info.value.status_code == 404


# --------------------------------------------------------------------------- #
# get_risk_return_curve
# --------------------------------------------------------------------------- #


class TestGetRiskReturnCurve:
    def _seed(self, db, run_id: int = 1):
        dataset = _create_valid_dataset(db)
        scenario = _create_scenario(db, dataset.id)
        data = [{"pd_medio": 0.05, "rentabilidade": 500.0, "decil": "1", "client_count": 10}]
        repo.save_distribution_metrics(db, run_id=run_id, scenario_id=scenario.id, dimension="risk_return", data=data)
        db.commit()

    def test_returns_points(self, db):
        self._seed(db)
        result = service.get_risk_return_curve(db, 1)
        assert result.run_id == 1
        assert len(result.points) == 1

    def test_point_fields_correct(self, db):
        self._seed(db)
        result = service.get_risk_return_curve(db, 1)
        p = result.points[0]
        assert p.decil == "1"
        assert p.client_count == 10

    def test_nonexistent_run_raises_404(self, db):
        with pytest.raises(HTTPException) as exc_info:
            service.get_risk_return_curve(db, 99999)
        assert exc_info.value.status_code == 404


# --------------------------------------------------------------------------- #
# get_cluster_impact
# --------------------------------------------------------------------------- #


class TestGetClusterImpact:
    def _seed(self, db, run_id: int = 1):
        dataset = _create_valid_dataset(db)
        scenario = _create_scenario(db, dataset.id)
        clusters = [
            {
                "decil": "D1", "client_count": 10,
                "limite_medio_atual": 1000.0, "limite_medio_novo": 1200.0,
                "variacao_percentual": 0.2, "inadimplencia_media": 0.05,
            }
        ]
        repo.save_cluster_metrics(db, run_id=run_id, scenario_id=scenario.id, clusters=clusters)
        db.commit()

    def test_returns_clusters(self, db):
        self._seed(db)
        result = service.get_cluster_impact(db, 1)
        assert result.run_id == 1
        assert len(result.clusters) == 1

    def test_cluster_fields_correct(self, db):
        self._seed(db)
        result = service.get_cluster_impact(db, 1)
        c = result.clusters[0]
        assert c.decil == "D1"
        assert c.client_count == 10

    def test_nonexistent_run_raises_404(self, db):
        with pytest.raises(HTTPException) as exc_info:
            service.get_cluster_impact(db, 99999)
        assert exc_info.value.status_code == 404
