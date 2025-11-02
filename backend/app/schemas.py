from pydantic import BaseModel, EmailStr, Field
from typing import Optional, Dict, Any, List
from datetime import datetime
from uuid import UUID

# Auth schemas
class UserLogin(BaseModel):
    email: EmailStr
    password: str

class Token(BaseModel):
    access_token: str
    token_type: str
    user: Dict[str, Any]

class UserResponse(BaseModel):
    id: UUID
    email: str
    name: str
    role: str
    
    class Config:
        from_attributes = True

# Robot schemas
class RobotResponse(BaseModel):
    id: UUID
    name: str
    serial: str
    model: str
    status: str
    mode: str
    last_seen: Optional[datetime]
    battery: float
    latitude: Optional[float]
    longitude: Optional[float]
    speed: float
    firmware_version: Optional[str]
    
    class Config:
        from_attributes = True

class RobotListResponse(BaseModel):
    robots: List[RobotResponse]
    total: int

# Command schemas
class CommandRequest(BaseModel):
    cmd: str
    params: Dict[str, Any] = {}

class CommandResponse(BaseModel):
    req_id: str
    status: str
    message: str

# Detection schemas
class DetectionResponse(BaseModel):
    id: UUID
    robot_id: UUID
    ts: datetime
    class_: str = Field(alias="class")
    confidence: float
    bbox: Dict[str, Any]
    img_url: Optional[str]
    latitude: Optional[float]
    longitude: Optional[float]
    
    class Config:
        from_attributes = True
        populate_by_name = True

class DetectionListResponse(BaseModel):
    detections: List[DetectionResponse]
    total: int

# Telemetry schemas
class TelemetryResponse(BaseModel):
    id: int
    robot_id: UUID
    ts: datetime
    battery: Optional[float]
    latitude: Optional[float]
    longitude: Optional[float]
    speed: Optional[float]
    basket_temp: Optional[float]
    basket_humidity: Optional[float]
    
    class Config:
        from_attributes = True

# Alert schemas
class AlertResponse(BaseModel):
    id: UUID
    robot_id: UUID
    alert_type: str
    severity: str
    message: str
    ts: datetime
    acknowledged: bool
    
    class Config:
        from_attributes = True
