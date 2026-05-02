from sqlalchemy import Column, Integer, String, Boolean, DateTime, ForeignKey, JSON, Float, Enum
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from app.database import Base
import enum

class ChaosMode(str, enum.Enum):
    NONE = "none"
    RANDOM_ERRORS = "random_errors"
    DELAY_SIMULATION = "delay_simulation"
    FULL = "full"

class Project(Base):
    __tablename__ = "projects"
    
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, index=True, nullable=False)
    slug = Column(String, unique=True, index=True, nullable=False)
    description = Column(String)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    is_active = Column(Boolean, default=True)
    requests_count = Column(Integer, default=0)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    
    user = relationship("User", back_populates="projects")
    endpoints = relationship("Endpoint", back_populates="project", cascade="all, delete-orphan")

class Endpoint(Base):
    __tablename__ = "endpoints"
    
    id = Column(Integer, primary_key=True, index=True)
    project_id = Column(Integer, ForeignKey("projects.id"), nullable=False)
    path = Column(String, nullable=False)
    method = Column(String, nullable=False)  # GET, POST, PUT, DELETE
    response_template = Column(JSON, nullable=False)
    status_code = Column(Integer, default=200)
    
    # Simulation settings
    delay_seconds = Column(Float, default=0.0)
    error_rate = Column(Float, default=0.0)  # 0.0 to 1.0
    chaos_mode = Column(Enum(ChaosMode), default=ChaosMode.NONE)
    
    # Advanced features
    headers = Column(JSON, default={})
    is_active = Column(Boolean, default=True)
    requests_count = Column(Integer, default=0)
    
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    
    project = relationship("Project", back_populates="endpoints")