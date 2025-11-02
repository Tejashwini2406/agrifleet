from sqlalchemy import Column, String, Float, Integer, DateTime, Boolean, ForeignKey, Text, JSON, BigInteger
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.sql import func
import uuid
from .database import Base

class User(Base):
    __tablename__ = "users"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    email = Column(String, unique=True, nullable=False)
    password_hash = Column(String, nullable=False)
    name = Column(String, nullable=False)
    role = Column(String, nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    last_login = Column(DateTime(timezone=True))

class Robot(Base):
    __tablename__ = "robots"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name = Column(String, nullable=False)
    serial = Column(String, unique=True, nullable=False)
    model = Column(String, nullable=False)
    status = Column(String, default='offline')
    mode = Column(String, default='idle')
    last_seen = Column(DateTime(timezone=True))
    battery = Column(Float, default=100.0)
    latitude = Column(Float)
    longitude = Column(Float)
    speed = Column(Float, default=0.0)
    firmware_version = Column(String)
    config = Column(JSON, default={})
    created_at = Column(DateTime(timezone=True), server_default=func.now())

class Detection(Base):
    __tablename__ = "detections"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    robot_id = Column(UUID(as_uuid=True), ForeignKey('robots.id', ondelete='CASCADE'))
    ts = Column(DateTime(timezone=True), nullable=False)
    class_ = Column('class', String, nullable=False)
    confidence = Column(Float, nullable=False)
    bbox = Column(JSON, nullable=False)
    img_url = Column(String)
    latitude = Column(Float)
    longitude = Column(Float)
    meta = Column(JSON, default={})

class Pick(Base):
    __tablename__ = "picks"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    robot_id = Column(UUID(as_uuid=True), ForeignKey('robots.id', ondelete='CASCADE'))
    detection_id = Column(UUID(as_uuid=True), ForeignKey('detections.id', ondelete='SET NULL'))
    ts = Column(DateTime(timezone=True), nullable=False)
    status = Column(String, nullable=False)
    img_url = Column(String)
    basket_temp = Column(Float)
    basket_humidity = Column(Float)
    notes = Column(Text)

class Telemetry(Base):
    __tablename__ = "telemetry"
    
    id = Column(BigInteger, primary_key=True, autoincrement=True)
    robot_id = Column(UUID(as_uuid=True), ForeignKey('robots.id', ondelete='CASCADE'))
    ts = Column(DateTime(timezone=True), nullable=False)
    battery = Column(Float)
    latitude = Column(Float)
    longitude = Column(Float)
    speed = Column(Float)
    basket_temp = Column(Float)
    basket_humidity = Column(Float)
    cpu_temp = Column(Float)
    disk_free_mb = Column(Float)
    data = Column(JSON, default={})

class CommandLog(Base):
    __tablename__ = "command_log"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    robot_id = Column(UUID(as_uuid=True), ForeignKey('robots.id', ondelete='CASCADE'))
    user_id = Column(UUID(as_uuid=True), ForeignKey('users.id', ondelete='SET NULL'))
    cmd = Column(String, nullable=False)
    params = Column(JSON, default={})
    req_id = Column(String, unique=True, nullable=False)
    status = Column(String, default='pending')
    ts = Column(DateTime(timezone=True), server_default=func.now())
    ack_ts = Column(DateTime(timezone=True))
    execution_time_ms = Column(Integer)

class Alert(Base):
    __tablename__ = "alerts"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    robot_id = Column(UUID(as_uuid=True), ForeignKey('robots.id', ondelete='CASCADE'))
    alert_type = Column(String, nullable=False)
    severity = Column(String, nullable=False)
    message = Column(Text, nullable=False)
    ts = Column(DateTime(timezone=True), server_default=func.now())
    acknowledged = Column(Boolean, default=False)
    acknowledged_by = Column(UUID(as_uuid=True), ForeignKey('users.id', ondelete='SET NULL'))
    acknowledged_at = Column(DateTime(timezone=True))
