-- Enable UUID extension
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";
CREATE EXTENSION IF NOT EXISTS "postgis";

-- Users table
CREATE TABLE users (
  id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
  email TEXT UNIQUE NOT NULL,
  password_hash TEXT NOT NULL,
  name TEXT NOT NULL,
  role TEXT NOT NULL CHECK (role IN ('OWNER', 'OPERATOR', 'VIEWER')),
  created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
  last_login TIMESTAMP
);

-- Robots table
CREATE TABLE robots (
  id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
  name TEXT NOT NULL,
  serial TEXT UNIQUE NOT NULL,
  model TEXT NOT NULL,
  status TEXT DEFAULT 'offline' CHECK (status IN ('online', 'offline', 'error', 'maintenance')),
  mode TEXT DEFAULT 'idle' CHECK (mode IN ('idle', 'auto', 'manual', 'returning')),
  last_seen TIMESTAMP,
  battery REAL DEFAULT 100.0,
  latitude REAL,
  longitude REAL,
  speed REAL DEFAULT 0.0,
  firmware_version TEXT,
  config JSONB DEFAULT '{}',
  created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Detections table
CREATE TABLE detections (
  id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
  robot_id UUID REFERENCES robots(id) ON DELETE CASCADE,
  ts TIMESTAMP NOT NULL,
  class TEXT NOT NULL,
  confidence REAL NOT NULL,
  bbox JSONB NOT NULL,
  img_url TEXT,
  latitude REAL,
  longitude REAL,
  meta JSONB DEFAULT '{}'
);
CREATE INDEX idx_detections_robot_ts ON detections (robot_id, ts DESC);
CREATE INDEX idx_detections_class ON detections (class);

-- Picks table
CREATE TABLE picks (
  id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
  robot_id UUID REFERENCES robots(id) ON DELETE CASCADE,
  detection_id UUID REFERENCES detections(id) ON DELETE SET NULL,
  ts TIMESTAMP NOT NULL,
  status TEXT NOT NULL CHECK (status IN ('success', 'failed', 'dropped')),
  img_url TEXT,
  basket_temp REAL,
  basket_humidity REAL,
  notes TEXT
);
CREATE INDEX idx_picks_robot_ts ON picks (robot_id, ts DESC);

-- Telemetry table (for lower frequency data; high-frequency goes to InfluxDB later)
CREATE TABLE telemetry (
  id BIGSERIAL PRIMARY KEY,
  robot_id UUID REFERENCES robots(id) ON DELETE CASCADE,
  ts TIMESTAMP NOT NULL,
  battery REAL,
  latitude REAL,
  longitude REAL,
  speed REAL,
  basket_temp REAL,
  basket_humidity REAL,
  cpu_temp REAL,
  disk_free_mb REAL,
  data JSONB DEFAULT '{}'
);
CREATE INDEX idx_telemetry_robot_ts ON telemetry (robot_id, ts DESC);

-- Command log table
CREATE TABLE command_log (
  id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
  robot_id UUID REFERENCES robots(id) ON DELETE CASCADE,
  user_id UUID REFERENCES users(id) ON DELETE SET NULL,
  cmd TEXT NOT NULL,
  params JSONB DEFAULT '{}',
  req_id TEXT UNIQUE NOT NULL,
  status TEXT DEFAULT 'pending' CHECK (status IN ('pending', 'sent', 'acknowledged', 'failed', 'timeout')),
  ts TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
  ack_ts TIMESTAMP,
  execution_time_ms INTEGER
);
CREATE INDEX idx_command_robot_ts ON command_log (robot_id, ts DESC);
CREATE INDEX idx_command_user ON command_log (user_id, ts DESC);

-- Alerts table
CREATE TABLE alerts (
  id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
  robot_id UUID REFERENCES robots(id) ON DELETE CASCADE,
  alert_type TEXT NOT NULL,
  severity TEXT NOT NULL CHECK (severity IN ('info', 'warning', 'critical')),
  message TEXT NOT NULL,
  ts TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
  acknowledged BOOLEAN DEFAULT FALSE,
  acknowledged_by UUID REFERENCES users(id) ON DELETE SET NULL,
  acknowledged_at TIMESTAMP
);
CREATE INDEX idx_alerts_robot_ts ON alerts (robot_id, ts DESC);
CREATE INDEX idx_alerts_unack ON alerts (acknowledged) WHERE acknowledged = FALSE;

-- Firmware table
CREATE TABLE firmware (
  id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
  robot_model TEXT NOT NULL,
  version TEXT NOT NULL,
  file_url TEXT NOT NULL,
  notes TEXT,
  uploaded_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
  UNIQUE(robot_model, version)
);

-- Insert default admin user (password: admin123)
-- Hash generated with: python -c "from passlib.context import CryptContext; print(CryptContext(schemes=['bcrypt']).hash('admin123'))"
INSERT INTO users (email, password_hash, name, role) VALUES 
('admin@agrifleet.com', '$2b$12$LQv3c1yqBWVHxkd0LHAkCOYz6TtxMQJqhN8/LewY5aeJKT.yW6W2.', 'Admin User', 'OWNER');

-- Insert sample robots
INSERT INTO robots (name, serial, model, status, firmware_version) VALUES 
('Robot Alpha', 'SN-001', 'HarvesterX1', 'offline', '1.0.0'),
('Robot Beta', 'SN-002', 'HarvesterX1', 'offline', '1.0.0'),
('Robot Gamma', 'SN-003', 'HarvesterX1', 'offline', '1.0.0');
