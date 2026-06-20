from sqlalchemy import Column, String, Integer, Float, DateTime, JSON
from sqlalchemy.sql import func
from app.core.database import Base


class HardwareProfile(Base):
    __tablename__ = "hardware_profiles"

    id = Column(Integer, primary_key=True, autoincrement=True)
    name = Column(String(255))
    cpu_model = Column(String(255))
    cpu_cores = Column(Integer)
    cpu_threads = Column(Integer)
    ram_total_gb = Column(Float)
    gpu_model = Column(String(255))
    gpu_vram_gb = Column(Float)
    gpu_count = Column(Integer, default=1)
    os_info = Column(String(255))
    python_version = Column(String(50))
    cuda_version = Column(String(50))
    detected_at = Column(DateTime, server_default=func.now())
    metadata = Column(JSON, default=dict)
