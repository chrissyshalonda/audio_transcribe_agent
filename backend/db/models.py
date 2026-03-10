from sqlalchemy import Column, Integer, String, Text, DateTime, JSON, ForeignKey
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from db.database import Base

class TranscriptionJob(Base):
    __tablename__ = "transcription_jobs"

    id = Column(String, primary_key=True, index=True)
    filename = Column(String, index=True)
    status = Column(String, default="pending")
    full_text = Column(Text, nullable=True)
    segments = Column(JSON, nullable=True)
    metadata_tags = Column(JSON, nullable=True) # For 24h file tags etc.
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    
    speakers = relationship("Speaker", back_populates="job", cascade="all, delete-orphan")

class Speaker(Base):
    __tablename__ = "speakers"
    
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, default="Unknown Speaker")
    label = Column(String, index=True) # e.g. SPEAKER_00
    job_id = Column(String, ForeignKey("transcription_jobs.id"))
    
    job = relationship("TranscriptionJob", back_populates="speakers")
