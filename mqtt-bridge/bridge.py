import paho.mqtt.client as mqtt
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
import json
import os
from datetime import datetime
import logging
import asyncio
import websockets

# Setup logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Configuration
DATABASE_URL = os.getenv("DATABASE_URL", "postgresql://agriuser:agripass123@postgres:5432/agrifleet")
MQTT_BROKER = os.getenv("MQTT_BROKER", "mosquitto")
MQTT_PORT = int(os.getenv("MQTT_PORT", "1883"))

# Database setup
engine = create_engine(DATABASE_URL)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

# WebSocket connections for broadcasting
ws_connections = set()

def get_db():
    db = SessionLocal()
    try:
        return db
    finally:
        db.close()

# MQTT callbacks
def on_connect(client, userdata, flags, rc):
    if rc == 0:
        logger.info("Connected to MQTT broker")
        # Subscribe to all robot topics
        client.subscribe("farm/robot/+/telemetry")
        client.subscribe("farm/robot/+/detection")
        client.subscribe("farm/robot/+/pick_status")
        client.subscribe("farm/robot/+/ack")
        client.subscribe("farm/robot/+/error")
        client.subscribe("farm/robot/+/heartbeat")
    else:
        logger.error(f"Failed to connect to MQTT broker: {rc}")

def on_message(client, userdata, msg):
    try:
        topic = msg.topic
        payload = json.loads(msg.payload.decode())
        
        logger.info(f"Received message on {topic}: {payload}")
        
        # Parse topic
        parts = topic.split('/')
        if len(parts) >= 4:
            robot_id = parts[2]
            message_type = parts[3]
            
            # Route to appropriate handler
            if message_type == "telemetry":
                handle_telemetry(robot_id, payload)
            elif message_type == "detection":
                handle_detection(robot_id, payload)
            elif message_type == "pick_status":
                handle_pick(robot_id, payload)
            elif message_type == "ack":
                handle_ack(robot_id, payload)
            elif message_type == "error":
                handle_error(robot_id, payload)
            elif message_type == "heartbeat":
                handle_heartbeat(robot_id, payload)
                
    except Exception as e:
        logger.error(f"Error processing message: {e}")

def handle_telemetry(robot_id, payload):
    db = SessionLocal()
    try:
        # Update robot status
        from sqlalchemy import text
        update_query = text("""
            UPDATE robots 
            SET status = 'online',
                last_seen = :ts,
                battery = :battery,
                latitude = :lat,
                longitude = :lon,
                speed = :speed,
                mode = :mode
            WHERE id = :robot_id
        """)
        
        db.execute(update_query, {
            'robot_id': robot_id,
            'ts': payload.get('ts', datetime.utcnow().isoformat()),
            'battery': payload.get('battery', 0),
            'lat': payload.get('lat'),
            'lon': payload.get('lon'),
            'speed': payload.get('speed', 0),
            'mode': payload.get('mode', 'auto')
        })
        
        # Insert telemetry record
        insert_query = text("""
            INSERT INTO telemetry (robot_id, ts, battery, latitude, longitude, speed, basket_temp, basket_humidity, data)
            VALUES (:robot_id, :ts, :battery, :lat, :lon, :speed, :basket_temp, :basket_humidity, :data)
        """)
        
        db.execute(insert_query, {
            'robot_id': robot_id,
            'ts': payload.get('ts', datetime.utcnow().isoformat()),
            'battery': payload.get('battery'),
            'lat': payload.get('lat'),
            'lon': payload.get('lon'),
            'speed': payload.get('speed'),
            'basket_temp': payload.get('basket_temp'),
            'basket_humidity': payload.get('basket_humidity'),
            'data': json.dumps(payload)
        })
        
        db.commit()
        
        # Broadcast to WebSocket clients
        broadcast_message({
            'type': 'telemetry',
            'robot_id': robot_id,
            'data': payload
        })
        
        # Check for alerts
        check_alerts(robot_id, payload, db)
        
    except Exception as e:
        logger.error(f"Error handling telemetry: {e}")
        db.rollback()
    finally:
        db.close()

def handle_detection(robot_id, payload):
    db = SessionLocal()
    try:
        from sqlalchemy import text
        insert_query = text("""
            INSERT INTO detections (robot_id, ts, class, confidence, bbox, img_url, latitude, longitude, meta)
            VALUES (:robot_id, :ts, :class, :confidence, :bbox, :img_url, :lat, :lon, :meta)
        """)
        
        db.execute(insert_query, {
            'robot_id': robot_id,
            'ts': payload.get('ts', datetime.utcnow().isoformat()),
            'class': payload.get('class', 'unknown'),
            'confidence': payload.get('conf', 0.0),
            'bbox': json.dumps(payload.get('bbox', {})),
            'img_url': payload.get('img_url'),
            'lat': payload.get('gps', {}).get('lat'),
            'lon': payload.get('gps', {}).get('lon'),
            'meta': json.dumps(payload)
        })
        
        db.commit()
        
        broadcast_message({
            'type': 'detection',
            'robot_id': robot_id,
            'data': payload
        })
        
    except Exception as e:
        logger.error(f"Error handling detection: {e}")
        db.rollback()
    finally:
        db.close()

def handle_pick(robot_id, payload):
    db = SessionLocal()
    try:
        from sqlalchemy import text
        insert_query = text("""
            INSERT INTO picks (robot_id, ts, status, img_url, basket_temp, basket_humidity, notes)
            VALUES (:robot_id, :ts, :status, :img_url, :basket_temp, :basket_humidity, :notes)
        """)
        
        db.execute(insert_query, {
            'robot_id': robot_id,
            'ts': payload.get('ts', datetime.utcnow().isoformat()),
            'status': payload.get('status', 'unknown'),
            'img_url': payload.get('image'),
            'basket_temp': payload.get('basket_temp'),
            'basket_humidity': payload.get('basket_humidity'),
            'notes': payload.get('pick_id')
        })
        
        db.commit()
        
        broadcast_message({
            'type': 'pick',
            'robot_id': robot_id,
            'data': payload
        })
        
    except Exception as e:
        logger.error(f"Error handling pick: {e}")
        db.rollback()
    finally:
        db.close()

def handle_ack(robot_id, payload):
    db = SessionLocal()
    try:
        from sqlalchemy import text
        update_query = text("""
            UPDATE command_log
            SET status = :status, ack_ts = :ack_ts
            WHERE req_id = :req_id
        """)
        
        db.execute(update_query, {
            'req_id': payload.get('req_id'),
            'status': 'acknowledged',
            'ack_ts': payload.get('ts', datetime.utcnow().isoformat())
        })
        
        db.commit()
        
        broadcast_message({
            'type': 'ack',
            'robot_id': robot_id,
            'data': payload
        })
        
    except Exception as e:
        logger.error(f"Error handling ack: {e}")
        db.rollback()
    finally:
        db.close()

def handle_error(robot_id, payload):
    db = SessionLocal()
    try:
        from sqlalchemy import text
        insert_query = text("""
            INSERT INTO alerts (robot_id, alert_type, severity, message)
            VALUES (:robot_id, :alert_type, :severity, :message)
        """)
        
        db.execute(insert_query, {
            'robot_id': robot_id,
            'alert_type': 'error',
            'severity': payload.get('severity', 'warning'),
            'message': payload.get('message', 'Unknown error')
        })
        
        db.commit()
        
        broadcast_message({
            'type': 'alert',
            'robot_id': robot_id,
            'data': payload
        })
        
    except Exception as e:
        logger.error(f"Error handling error message: {e}")
        db.rollback()
    finally:
        db.close()

def handle_heartbeat(robot_id, payload):
    db = SessionLocal()
    try:
        from sqlalchemy import text
        update_query = text("""
            UPDATE robots 
            SET last_seen = :ts, status = 'online'
            WHERE id = :robot_id
        """)
        
        db.execute(update_query, {
            'robot_id': robot_id,
            'ts': payload.get('ts', datetime.utcnow().isoformat())
        })
        
        db.commit()
        
    except Exception as e:
        logger.error(f"Error handling heartbeat: {e}")
        db.rollback()
    finally:
        db.close()

def check_alerts(robot_id, telemetry, db):
    """Check telemetry for alert conditions"""
    try:
        from sqlalchemy import text
        battery = telemetry.get('battery', 100)
        
        # Low battery alert
        if battery < 20:
            insert_alert = text("""
                INSERT INTO alerts (robot_id, alert_type, severity, message)
                VALUES (:robot_id, 'low_battery', 'warning', :message)
            """)
            db.execute(insert_alert, {
                'robot_id': robot_id,
                'message': f'Battery low: {battery}%'
            })
            db.commit()
            
            broadcast_message({
                'type': 'alert',
                'robot_id': robot_id,
                'data': {
                    'alert_type': 'low_battery',
                    'severity': 'warning',
                    'message': f'Battery low: {battery}%'
                }
            })
    except Exception as e:
        logger.error(f"Error checking alerts: {e}")

def broadcast_message(message):
    """Broadcast message to all WebSocket clients"""
    # In a real implementation, this would connect to the backend WebSocket
    logger.info(f"Broadcasting: {message}")

# Main execution
if __name__ == "__main__":
    logger.info("Starting MQTT Bridge Service")
    
    client = mqtt.Client()
    client.on_connect = on_connect
    client.on_message = on_message
    
    logger.info(f"Connecting to MQTT broker at {MQTT_BROKER}:{MQTT_PORT}")
    client.connect(MQTT_BROKER, MQTT_PORT, 60)
    
    # Blocking call that processes network traffic, dispatches callbacks
    client.loop_forever()
