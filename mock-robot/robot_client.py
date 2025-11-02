import paho.mqtt.client as mqtt
import json
import time
import random
import os
from datetime import datetime
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Configuration
MQTT_BROKER = os.getenv("MQTT_BROKER", "mosquitto")
MQTT_PORT = int(os.getenv("MQTT_PORT", "1883"))
ROBOT_ID = os.getenv("ROBOT_ID", "7715cc39-0607-4ff3-bdbe-3d37fa9e5f4b")

# Robot state
robot_state = {
    "battery": 100.0,
    "lat": 12.9716 + random.uniform(-0.01, 0.01),  # Bangalore coordinates
    "lon": 77.5946 + random.uniform(-0.01, 0.01),
    "mode": "auto",
    "speed": 0.3,
    "basket_temp": 4.0,
    "basket_humidity": 60.0,
    "picks_today": 0
}

def on_connect(client, userdata, flags, rc):
    if rc == 0:
        logger.info(f"Robot {ROBOT_ID} connected to MQTT broker")
        # Subscribe to command topic
        client.subscribe(f"farm/robot/{ROBOT_ID}/cmd")
    else:
        logger.error(f"Failed to connect: {rc}")

def on_message(client, userdata, msg):
    try:
        payload = json.loads(msg.payload.decode())
        logger.info(f"Received command: {payload}")
        
        req_id = payload.get("req_id")
        cmd = payload.get("cmd")
        params = payload.get("params", {})
        
        # Process command
        if cmd == "manual_drive":
            robot_state["mode"] = "manual"
            robot_state["speed"] = params.get("vx", 0.0)
            logger.info(f"Manual drive: speed={robot_state['speed']}")
            
        elif cmd == "return_to_base":
            robot_state["mode"] = "returning"
            logger.info("Returning to base")
            
        elif cmd == "pause":
            robot_state["mode"] = "idle"
            robot_state["speed"] = 0.0
            logger.info("Paused")
            
        elif cmd == "resume":
            robot_state["mode"] = "auto"
            logger.info("Resumed autonomous mode")
        
        # Send acknowledgment
        ack_topic = f"farm/robot/{ROBOT_ID}/ack"
        ack_payload = {
            "req_id": req_id,
            "status": "accepted",
            "ts": datetime.utcnow().isoformat() + "Z"
        }
        client.publish(ack_topic, json.dumps(ack_payload), qos=1)
        
    except Exception as e:
        logger.error(f"Error processing command: {e}")

def publish_telemetry(client):
    """Publish telemetry data"""
    # Simulate battery drain
    robot_state["battery"] -= random.uniform(0.01, 0.05)
    if robot_state["battery"] < 0:
        robot_state["battery"] = 100.0  # Simulate recharge
    
    # Simulate movement
    if robot_state["mode"] in ["auto", "manual"]:
        robot_state["lat"] += random.uniform(-0.0001, 0.0001)
        robot_state["lon"] += random.uniform(-0.0001, 0.0001)
    
    # Simulate basket temperature variation
    robot_state["basket_temp"] += random.uniform(-0.2, 0.2)
    robot_state["basket_humidity"] += random.uniform(-1, 1)
    
    payload = {
        "ts": datetime.utcnow().isoformat() + "Z",
        "lat": round(robot_state["lat"], 6),
        "lon": round(robot_state["lon"], 6),
        "battery": round(robot_state["battery"], 2),
        "mode": robot_state["mode"],
        "speed": round(robot_state["speed"], 2),
        "basket_temp": round(robot_state["basket_temp"], 1),
        "basket_humidity": round(robot_state["basket_humidity"], 1)
    }
    
    topic = f"farm/robot/{ROBOT_ID}/telemetry"
    client.publish(topic, json.dumps(payload), qos=1)
    logger.info(f"Published telemetry: battery={payload['battery']}%, mode={payload['mode']}")

def publish_detection(client):
    """Publish fruit detection"""
    classes = ["ripe", "unripe", "damaged"]
    class_choice = random.choice(classes)
    confidence = random.uniform(0.7, 0.99)
    
    payload = {
        "id": f"det_{int(time.time())}",
        "ts": datetime.utcnow().isoformat() + "Z",
        "class": class_choice,
        "conf": round(confidence, 2),
        "bbox": [random.randint(100, 500), random.randint(100, 400), 120, 120],
        "img_url": f"s3://bucket/robot/{ROBOT_ID}/det_{int(time.time())}.jpg",
        "gps": {
            "lat": round(robot_state["lat"], 6),
            "lon": round(robot_state["lon"], 6)
        }
    }
    
    topic = f"farm/robot/{ROBOT_ID}/detection"
    client.publish(topic, json.dumps(payload), qos=1)
    logger.info(f"Published detection: {class_choice} (conf={confidence:.2f})")

def publish_pick(client):
    """Publish pick attempt"""
    status = random.choice(["success", "success", "success", "failed"])  # 75% success rate
    
    if status == "success":
        robot_state["picks_today"] += 1
    
    payload = {
        "pick_id": f"pick_{int(time.time())}",
        "status": status,
        "ts": datetime.utcnow().isoformat() + "Z",
        "image": f"s3://bucket/robot/{ROBOT_ID}/pick_{int(time.time())}.jpg",
        "basket_temp": round(robot_state["basket_temp"], 1),
        "basket_humidity": round(robot_state["basket_humidity"], 1)
    }
    
    topic = f"farm/robot/{ROBOT_ID}/pick_status"
    client.publish(topic, json.dumps(payload), qos=1)
    logger.info(f"Published pick: {status} (total today: {robot_state['picks_today']})")

def main():
    logger.info(f"Starting Mock Robot: {ROBOT_ID}")
    
    client = mqtt.Client()
    client.on_connect = on_connect
    client.on_message = on_message
    
    logger.info(f"Connecting to {MQTT_BROKER}:{MQTT_PORT}")
    client.connect(MQTT_BROKER, MQTT_PORT, 60)
    client.loop_start()
    
    # Main loop
    telemetry_counter = 0
    detection_counter = 0
    
    try:
        while True:
            # Publish telemetry every 2 seconds
            publish_telemetry(client)
            telemetry_counter += 1
            
            # Publish detection every 10 seconds (5 telemetry cycles)
            if telemetry_counter % 5 == 0:
                publish_detection(client)
                detection_counter += 1
            
            # Publish pick result every 20 seconds
            if telemetry_counter % 10 == 0 and detection_counter > 0:
                publish_pick(client)
            
            time.sleep(2)
            
    except KeyboardInterrupt:
        logger.info("Shutting down robot client")
        client.loop_stop()
        client.disconnect()

if __name__ == "__main__":
    main()
