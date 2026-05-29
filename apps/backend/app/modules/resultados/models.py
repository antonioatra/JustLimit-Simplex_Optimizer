import uuid
from datetime import datetime

from sqlalchemy import Column, DateTime, Float, Integer, JSON, String, Text

from app.core.database import Base


def new_uuid() -> str:
    return str(uuid.uuid4())


class OptimizationClientResult(Base):
    __tablename__ = "optimization_client_results"

    id = Column(Integer, primary_key=True, autoincrement=True)
    run_id = Column(String, nullable=False, index=True)
    token = Column(String, nullable=False, index=True)
    safra_ref_uso = Column(String, nullable=True, index=True)
    score_interno = Column(Integer, nullable=True)
    pd_produto = Column(Float, nullable=True, index=True)
    renda_estimada = Column(Float, nullable=True, index=True)
    delta_capacidade_pagamento = Column(Float, nullable=True)
    limite_atual = Column(Float, nullable=False, default=0.0)
    novo_limite = Column(Float, nullable=False, default=0.0)
    variacao_absoluta = Column(Float, nullable=False, default=0.0)
    variacao_percentual = Column(Float, nullable=False, default=0.0)
    decil_risco = Column(String, nullable=True, index=True)
    perfil_risco = Column(String, nullable=True, index=True)
    decisao = Column(String, nullable=False)
    receita_esperada = Column(Float, nullable=False, default=0.0)
    perda_esperada = Column(Float, nullable=False, default=0.0)
    rentabilidade_esperada = Column(Float, nullable=False, default=0.0)
    raw_data = Column(JSON, nullable=False, default=dict)
    created_at = Column(DateTime, nullable=False, default=datetime.utcnow)


class Export(Base):
    __tablename__ = "exports"

    id = Column(String, primary_key=True, default=new_uuid)
    run_id = Column(String, nullable=False, index=True)
    job_id = Column(String, nullable=False, index=True)
    export_type = Column(String, nullable=False)
    status = Column(String, nullable=False)
    storage_path = Column(String, nullable=True)
    download_url = Column(String, nullable=True)
    error_message = Column(Text, nullable=True)
    created_at = Column(DateTime, nullable=False, default=datetime.utcnow)
    completed_at = Column(DateTime, nullable=True)


class AuditLog(Base):
    __tablename__ = "audit_logs"

    id = Column(Integer, primary_key=True, autoincrement=True)
    run_id = Column(String, nullable=True, index=True)
    event_type = Column(String, nullable=False, index=True)
    actor_id = Column(String, nullable=False, default="system")
    details = Column(JSON, nullable=False, default=dict)
    created_at = Column(DateTime, nullable=False, default=datetime.utcnow)


class MaterializedMetric(Base):
    __tablename__ = "materialized_metrics"

    id = Column(Integer, primary_key=True, autoincrement=True)
    run_id = Column(String, nullable=False, index=True)
    metric_key = Column(String, nullable=False)
    metric_value = Column(Float, nullable=False)
    dimension = Column(String, nullable=True)
    created_at = Column(DateTime, nullable=False, default=datetime.utcnow)
