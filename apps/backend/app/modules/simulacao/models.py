from datetime import datetime

from sqlalchemy import Column, DateTime, Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import relationship

from app.core.database import Base
from app.shared.enums import DatasetStatus


class Dataset(Base):
    __tablename__ = "datasets"

    id = Column(Integer, primary_key=True, autoincrement=True)
    filename = Column(String(255), nullable=False)
    row_count = Column(Integer, nullable=False, default=0)
    status = Column(String(20), nullable=False, default=DatasetStatus.INVALID)
    error_count = Column(Integer, nullable=False, default=0)
    warning_count = Column(Integer, nullable=False, default=0)
    created_at = Column(DateTime, nullable=False, default=datetime.utcnow)

    rows = relationship("DatasetRow", back_populates="dataset", cascade="all, delete-orphan")
    issues = relationship("DatasetValidationIssue", back_populates="dataset", cascade="all, delete-orphan")
    scenarios = relationship("Scenario", back_populates="dataset")


class DatasetRow(Base):
    __tablename__ = "dataset_rows"

    id = Column(Integer, primary_key=True, autoincrement=True)
    dataset_id = Column(Integer, ForeignKey("datasets.id"), nullable=False)
    row_number = Column(Integer, nullable=False)
    safra_ref_uso = Column(String(50))
    score_interno = Column(Integer)
    pd_produto = Column(Float)
    score_generico_1 = Column(Integer)
    score_generico_2 = Column(Integer)
    capacidade_pagamento = Column(Float)
    delta_capacidade_pagamento = Column(Float)
    flag_filtros = Column(Integer)
    score_propensao_contrato = Column(Float)
    score_credito_cross = Column(Float)
    renda_estimada = Column(Float)
    fx_idade = Column(String(20))
    limite_ofertado = Column(Float)
    flag_contrato = Column(Integer)
    flag_ativacao = Column(Integer)
    over30mob3 = Column(Float)
    token = Column(String(100))

    dataset = relationship("Dataset", back_populates="rows")


class DatasetValidationIssue(Base):
    __tablename__ = "dataset_validation_issues"

    id = Column(Integer, primary_key=True, autoincrement=True)
    dataset_id = Column(Integer, ForeignKey("datasets.id"), nullable=False)
    issue_type = Column(String(10), nullable=False)  # "error" | "warning"
    row_number = Column(Integer, nullable=False, default=0)
    field = Column(String(100), nullable=False)
    message = Column(String(500), nullable=False)

    dataset = relationship("Dataset", back_populates="issues")


class Scenario(Base):
    __tablename__ = "scenarios"

    id = Column(Integer, primary_key=True, autoincrement=True)
    dataset_id = Column(Integer, ForeignKey("datasets.id"), nullable=False)
    lgd = Column(Float, nullable=False)
    taxa_uso = Column(Float, nullable=False)
    multiplo_limite = Column(Integer, nullable=False, default=50)
    limite_minimo = Column(Float, nullable=False, default=200.0)
    limite_maximo = Column(Float, nullable=False, default=25000.0)
    volume_max = Column(Float, nullable=True)
    piso_operacionalizacao = Column(Float, nullable=True)
    tolerancia_risco_fisico = Column(Integer, nullable=False, default=5)
    tolerancia_risco_financeiro = Column(Integer, nullable=False, default=5)
    created_at = Column(DateTime, nullable=False, default=datetime.utcnow)

    dataset = relationship("Dataset", back_populates="scenarios")
    simulation_metrics = relationship("SimulationMetrics", back_populates="scenario", cascade="all, delete-orphan")
    distribution_metrics = relationship("DistributionMetrics", back_populates="scenario", cascade="all, delete-orphan")
    cluster_metrics = relationship("ClusterMetrics", back_populates="scenario", cascade="all, delete-orphan")


class SimulationMetrics(Base):
    """Aggregate metrics stored after an optimization run completes."""

    __tablename__ = "simulation_metrics"

    id = Column(Integer, primary_key=True, autoincrement=True)
    run_id = Column(String(100), nullable=False, unique=True, index=True)
    scenario_id = Column(Integer, ForeignKey("scenarios.id"), nullable=False)
    publico_elegivel = Column(Integer, nullable=False, default=0)
    limite_total = Column(Float, nullable=False, default=0.0)
    limite_medio_atual = Column(Float, nullable=False, default=0.0)
    limite_medio_novo = Column(Float, nullable=False, default=0.0)
    receita_projetada = Column(Float, nullable=False, default=0.0)
    perda_esperada = Column(Float, nullable=False, default=0.0)
    rentabilidade_esperada = Column(Float, nullable=False, default=0.0)
    inadimplencia_fisica = Column(Float, nullable=False, default=0.0)
    inadimplencia_financeira = Column(Float, nullable=False, default=0.0)
    # Baseline fields for comparison
    baseline_limite_total = Column(Float, nullable=False, default=0.0)
    baseline_limite_medio = Column(Float, nullable=False, default=0.0)
    baseline_receita = Column(Float, nullable=False, default=0.0)
    baseline_perda = Column(Float, nullable=False, default=0.0)
    baseline_inadimplencia_fisica = Column(Float, nullable=False, default=0.0)
    baseline_inadimplencia_financeira = Column(Float, nullable=False, default=0.0)
    created_at = Column(DateTime, nullable=False, default=datetime.utcnow)

    scenario = relationship("Scenario", back_populates="simulation_metrics")


class DistributionMetrics(Base):
    """Stores distribution data as JSON per dimension (renda, risco, safra, decisao)."""

    __tablename__ = "distribution_metrics"

    id = Column(Integer, primary_key=True, autoincrement=True)
    run_id = Column(String(100), nullable=False, index=True)
    scenario_id = Column(Integer, ForeignKey("scenarios.id"), nullable=False)
    dimension = Column(String(50), nullable=False)  # renda | risco | safra | decisao
    data_json = Column(Text, nullable=False)

    scenario = relationship("Scenario", back_populates="distribution_metrics")


class ClusterMetrics(Base):
    """Stores per-decil or per-cluster impact metrics."""

    __tablename__ = "cluster_metrics"

    id = Column(Integer, primary_key=True, autoincrement=True)
    run_id = Column(String(100), nullable=False, index=True)
    scenario_id = Column(Integer, ForeignKey("scenarios.id"), nullable=False)
    decil = Column(String(20), nullable=False)
    client_count = Column(Integer, nullable=False, default=0)
    limite_medio_atual = Column(Float, nullable=False, default=0.0)
    limite_medio_novo = Column(Float, nullable=False, default=0.0)
    variacao_percentual = Column(Float, nullable=False, default=0.0)
    inadimplencia_media = Column(Float, nullable=False, default=0.0)

    scenario = relationship("Scenario", back_populates="cluster_metrics")
