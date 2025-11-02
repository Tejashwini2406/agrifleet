from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from sqlalchemy import desc
from typing import Optional
from uuid import UUID
from datetime import datetime
from ..database import get_db
from ..models import Detection, User
from ..schemas import DetectionResponse, DetectionListResponse
from ..dependencies import get_current_user

router = APIRouter(prefix="/api/detections", tags=["detections"])

@router.get("", response_model=DetectionListResponse)
async def list_detections(
    robot_id: Optional[UUID] = None,
    class_name: Optional[str] = Query(None, alias="class"),
    from_date: Optional[datetime] = None,
    to_date: Optional[datetime] = None,
    limit: int = 100,
    offset: int = 0,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    query = db.query(Detection)
    
    if robot_id:
        query = query.filter(Detection.robot_id == robot_id)
    if class_name:
        query = query.filter(Detection.class_ == class_name)
    if from_date:
        query = query.filter(Detection.ts >= from_date)
    if to_date:
        query = query.filter(Detection.ts <= to_date)
    
    total = query.count()
    detections = query.order_by(desc(Detection.ts)).limit(limit).offset(offset).all()
    
    return {
        "detections": detections,
        "total": total
    }
