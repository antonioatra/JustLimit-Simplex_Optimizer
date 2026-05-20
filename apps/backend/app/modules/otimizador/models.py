import uuid
from datetime import datetime

from sqlalchemy import Column, DateTime, Float, ForeignKey, Integer, JSON, String, Text

from app.core.database import Base

def new_uuid() -> str:
    return str(uuid.uuid4())

class OptimizationRun(Base):
    __tablename__ = "optimization_runs"

    id = Column (String, primary_key = True, default = new_uuid)
    job_id = Column (String, nullable = False, unique = True, index = True)
    scenario_id = Column (String, ForeignKey("scenarios.id"), nullable = False, index = True)
    dataset_id = Column (String, ForeignKey("datasets.id"), nullable = False, index = True)