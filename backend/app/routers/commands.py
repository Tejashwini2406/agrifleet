from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from uuid import UUID
import uuid
import json
import paho.mqtt.client as mqtt
import os
from ..database import get_db
from ..models import Robot, CommandLog, User
from ..schemas import CommandRequest, CommandResponse
from ..dependencies import get_current_user, require_role

router = APIRouter(prefix="/api/robot", tags=["commands"])

# MQTT client setup
MQTT_BROKER = os.getenv("MQTT_BROKER", "mosquitto")
MQTT_PORT = int(os.getenv("MQTT_PORT", "1883"))

mqtt_client = mqtt.Client()

def connect_mqtt():
    try:
        mqtt_client.connect(MQTT_BROKER, MQTT_PORT, 60)
        mqtt_client.loop_start()
    except:
        pass  # Will retry on command send

connect_mqtt()

@router.post("/{robot_id}/cmd", response_model=CommandResponse)
async def send_command(
    robot_id: UUID,
    command: CommandRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role(["OWNER", "OPERATOR"]))
):
    # Check robot exists
    robot = db.query(Robot).filter(Robot.id == robot_id).first()
    if not robot:
        raise HTTPException(status_code=404, detail="Robot not found")
    
    # Generate unique request ID
    req_id = f"req_{uuid.uuid4().hex[:12]}"
    
    # Log command
    cmd_log = CommandLog(
        robot_id=robot_id,
        user_id=current_user.id,
        cmd=command.cmd,
        params=command.params,
        req_id=req_id,
        status='pending'
    )
    db.add(cmd_log)
    db.commit()
    
    # Publish to MQTT
    topic = f"farm/robot/{robot_id}/cmd"
    payload = {
        "req_id": req_id,
        "cmd": command.cmd,
        "params": command.params,
        "user": current_user.email
    }
    
    try:
        result = mqtt_client.publish(topic, json.dumps(payload), qos=1)
        if result.rc == 0:
            cmd_log.status = 'sent'
            db.commit()
            return {
                "req_id": req_id,
                "status": "sent",
                "message": f"Command {command.cmd} sent to robot {robot.name}"
            }
        else:
            cmd_log.status = 'failed'
            db.commit()
            raise HTTPException(status_code=500, detail="Failed to publish command to MQTT")
    except Exception as e:
        cmd_log.status = 'failed'
        db.commit()
        raise HTTPException(status_code=500, detail=f"MQTT error: {str(e)}")
