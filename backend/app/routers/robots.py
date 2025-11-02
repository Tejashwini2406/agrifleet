from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy import desc
from typing import List, Optional
from uuid import UUID
from ..database import get_db
from ..models import Robot, Telemetry, Alert, User
from ..schemas import RobotResponse, RobotListResponse, TelemetryResponse, AlertResponse
from ..dependencies import get_current_user

router = APIRouter(prefix="/api/robots", tags=["robots"])

@router.get("", response_model=RobotListResponse)
async def list_robots(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    robots = db.query(Robot).all()
    return {
        "robots": robots,
        "total": len(robots)
    }

@router.get("/{robot_id}", response_model=RobotResponse)
async def get_robot(
    robot_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    robot = db.query(Robot).filter(Robot.id == robot_id).first()
    if not robot:
        raise HTTPException(status_code=404, detail="Robot not found")
    return robot

@router.get("/{robot_id}/telemetry", response_model=List[TelemetryResponse])
async def get_robot_telemetry(
    robot_id: UUID,
    limit: int = 100,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    telemetry = db.query(Telemetry)\
        .filter(Telemetry.robot_id == robot_id)\
        .order_by(desc(Telemetry.ts))\
        .limit(limit)\
        .all()
    return telemetry

@router.get("/{robot_id}/alerts", response_model=List[AlertResponse])
async def get_robot_alerts(
    robot_id: UUID,
    limit: int = 50,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    alerts = db.query(Alert)\
        .filter(Alert.robot_id == robot_id)\
        .order_by(desc(Alert.ts))\
        .limit(limit)\
        .all()
    return alerts
