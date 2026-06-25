"""Unit tests for SimulationParametersInput (app/modules/simulacao/schemas.py)."""

import pytest
from pydantic import ValidationError

from app.modules.simulacao.schemas import SimulationParametersInput


_BASE = {
    "dataset_id": 1,
    "lgd": 0.5,
    "taxa_uso": 0.3,
    "multiplo_limite": 50,
    "limite_minimo": 200.0,
    "limite_maximo": 25000.0,
    "tolerancia_risco_fisico": 5,
    "tolerancia_risco_financeiro": 5,
}


# --------------------------------------------------------------------------- #
# Valid inputs
# --------------------------------------------------------------------------- #


def test_valid_params_accepted():
    p = SimulationParametersInput(**_BASE)
    assert p.lgd == 0.5
    assert p.taxa_uso == 0.3
    assert p.dataset_id == 1


def test_defaults_applied_when_omitted():
    p = SimulationParametersInput(dataset_id=1, lgd=0.4, taxa_uso=0.2)
    assert p.multiplo_limite == 50
    assert p.limite_minimo == 200.0
    assert p.limite_maximo == 25000.0
    assert p.tolerancia_risco_fisico == 5
    assert p.tolerancia_risco_financeiro == 5
    assert p.piso_operacionalizacao is None


def test_lgd_boundary_zero_accepted():
    SimulationParametersInput(**{**_BASE, "lgd": 0.0})


def test_lgd_boundary_one_accepted():
    SimulationParametersInput(**{**_BASE, "lgd": 1.0})


def test_taxa_uso_boundary_zero_accepted():
    SimulationParametersInput(**{**_BASE, "taxa_uso": 0.0})


def test_taxa_uso_boundary_one_accepted():
    SimulationParametersInput(**{**_BASE, "taxa_uso": 1.0})


def test_limite_maximo_equal_minimo_accepted():
    p = SimulationParametersInput(**{**_BASE, "limite_minimo": 500.0, "limite_maximo": 500.0})
    assert p.limite_maximo == p.limite_minimo


def test_tolerancia_boundary_zero_accepted():
    SimulationParametersInput(**{**_BASE, "tolerancia_risco_fisico": 0, "tolerancia_risco_financeiro": 0})


def test_tolerancia_boundary_ten_accepted():
    SimulationParametersInput(**{**_BASE, "tolerancia_risco_fisico": 10, "tolerancia_risco_financeiro": 10})


def test_piso_operacionalizacao_optional_value():
    p = SimulationParametersInput(**{**_BASE, "piso_operacionalizacao": 150.0})
    assert p.piso_operacionalizacao == 150.0


# --------------------------------------------------------------------------- #
# Invalid inputs
# --------------------------------------------------------------------------- #


def test_lgd_above_one_raises():
    with pytest.raises(ValidationError):
        SimulationParametersInput(**{**_BASE, "lgd": 1.01})


def test_lgd_negative_raises():
    with pytest.raises(ValidationError):
        SimulationParametersInput(**{**_BASE, "lgd": -0.1})


def test_taxa_uso_above_one_raises():
    with pytest.raises(ValidationError):
        SimulationParametersInput(**{**_BASE, "taxa_uso": 1.01})


def test_taxa_uso_negative_raises():
    with pytest.raises(ValidationError):
        SimulationParametersInput(**{**_BASE, "taxa_uso": -0.01})


def test_limite_maximo_below_minimo_raises():
    with pytest.raises(ValidationError):
        SimulationParametersInput(**{**_BASE, "limite_minimo": 5000.0, "limite_maximo": 1000.0})


def test_tolerancia_risco_fisico_above_ten_raises():
    with pytest.raises(ValidationError):
        SimulationParametersInput(**{**_BASE, "tolerancia_risco_fisico": 11})


def test_tolerancia_risco_financeiro_negative_raises():
    with pytest.raises(ValidationError):
        SimulationParametersInput(**{**_BASE, "tolerancia_risco_financeiro": -1})


def test_multiplo_limite_zero_raises():
    with pytest.raises(ValidationError):
        SimulationParametersInput(**{**_BASE, "multiplo_limite": 0})
