import uuid
from datetime import datetime, timezone

from sqlalchemy import Boolean, Column, DateTime, Float, ForeignKey, Integer, JSON, String, Text

from app.core.database import Base


def new_uuid() -> str:
    return str(uuid.uuid4())


def _now() -> datetime:
    return datetime.now(timezone.utc)


class OptimizationRun(Base):
    __tablename__ = "optimization_runs"

    id = Column(String, primary_key=True, default=new_uuid)
    job_id = Column(String, nullable=False, unique=True, index=True)
    scenario_id = Column(Integer, ForeignKey("scenarios.id"), nullable=False, index=True)
    dataset_id = Column(Integer, ForeignKey("datasets.id"), nullable=False, index=True)
    user_id = Column(String, nullable=False, default="anonymous")
    status = Column(String, nullable=False)
    solver_name = Column(String, nullable=True)
    objective_value = Column(Float, nullable=True)
    results_prefix = Column(String(500), nullable=True)
    # True quando a tabela de resultados por-cliente terminou de ser gravada. A run
    # fica COMPLETED assim que as métricas/sumário ficam prontos; o detalhe por-cliente
    # (14,5M linhas) é gravado em background e marca esta flag ao concluir.
    results_ready = Column(Boolean, nullable=False, default=False)
    error_message = Column(Text, nullable=True)
    solver_metadata = Column(JSON, nullable=False, default=dict)
    created_at = Column(DateTime, nullable=False, default=_now)
    updated_at = Column(DateTime, nullable=False, default=_now)
    completed_at = Column(DateTime, nullable=True)


class OptimizationError(Base):
    __tablename__ = "optimization_errors"

    id = Column(Integer, primary_key=True, autoincrement=True)
    run_id = Column(String, ForeignKey("optimization_runs.id"), nullable=False, index=True)
    error_code = Column(String, nullable=False)
    error_message = Column(Text, nullable=False)
    created_at = Column(DateTime, nullable=False, default=_now)


class OptimizationLog(Base):
    __tablename__ = "optimization_logs"

    id = Column(Integer, primary_key=True, autoincrement=True)
    run_id = Column(String, ForeignKey("optimization_runs.id"), nullable=False, index=True)
    status = Column(String, nullable=False)
    message = Column(Text, nullable=False)
    created_at = Column(DateTime, nullable=False, default=_now)


class EventMessage(Base):
    __tablename__ = "event_messages"

    id = Column(String, primary_key=True, default=new_uuid)
    event_name = Column(String, nullable=False, index=True)
    event_version = Column(Integer, nullable=False, default=1)
    payload = Column(JSON, nullable=False)
    job_id = Column(String, nullable=True, index=True)
    run_id = Column(String, nullable=True, index=True)
    status = Column(String, nullable=False)
    attempts = Column(Integer, nullable=False, default=0)
    last_error = Column(Text, nullable=True)
    created_at = Column(DateTime, nullable=False, default=_now)
    updated_at = Column(DateTime, nullable=False, default=_now)
    consumed_at = Column(DateTime, nullable=True)


class DeadLetterEvent(Base):
    __tablename__ = "dead_letter_events"

    id = Column(Integer, primary_key=True, autoincrement=True)
    event_message_id = Column(String, ForeignKey("event_messages.id"), nullable=False)
    event_name = Column(String, nullable=False)
    payload = Column(JSON, nullable=False)
    error_message = Column(Text, nullable=False)
    created_at = Column(DateTime, nullable=False, default=_now)
