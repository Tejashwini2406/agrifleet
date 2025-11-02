import React, { useState, useEffect } from 'react';
import { useParams } from 'react-router-dom';
import axios from 'axios';
import './RobotDetail.css';

const API_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000';

function RobotDetail() {
  const { robotId } = useParams();
  const [robot, setRobot] = useState(null);
  const [telemetry, setTelemetry] = useState([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    fetchRobotData();
    const interval = setInterval(fetchRobotData, 3000);
    return () => clearInterval(interval);
  }, [robotId]);

  const fetchRobotData = async () => {
    try {
      const token = localStorage.getItem('token');
      const [robotRes, telemetryRes] = await Promise.all([
        axios.get(`${API_URL}/api/robots/${robotId}`, {
          headers: { Authorization: `Bearer ${token}` },
        }),
        axios.get(`${API_URL}/api/robots/${robotId}/telemetry?limit=10`, {
          headers: { Authorization: `Bearer ${token}` },
        }),
      ]);
      setRobot(robotRes.data);
      setTelemetry(telemetryRes.data);
      setLoading(false);
    } catch (err) {
      console.error('Failed to fetch robot data:', err);
      setLoading(false);
    }
  };

  const sendCommand = async (cmd) => {
    try {
      const token = localStorage.getItem('token');
      await axios.post(
        `${API_URL}/api/robots/${robotId}/command`,
        { cmd, params: {} },
        { headers: { Authorization: `Bearer ${token}` } }
      );
      alert(`Command "${cmd}" sent successfully`);
    } catch (err) {
      alert('Failed to send command');
    }
  };

  if (loading) return <div className="loading">Loading robot details...</div>;
  if (!robot) return <div className="error">Robot not found</div>;

  return (
    <div className="robot-detail">
      <h1>{robot.name}</h1>
      
      <div className="robot-info">
        <div className="info-card">
          <h3>Status</h3>
          <p className={`status-badge ${robot.status}`}>{robot.status}</p>
        </div>
        <div className="info-card">
          <h3>Battery</h3>
          <p>{robot.battery ? `${robot.battery.toFixed(1)}%` : 'N/A'}</p>
        </div>
        <div className="info-card">
          <h3>Mode</h3>
          <p>{robot.mode || 'idle'}</p>
        </div>
        <div className="info-card">
          <h3>Speed</h3>
          <p>{robot.speed ? `${robot.speed.toFixed(2)} m/s` : '0 m/s'}</p>
        </div>
      </div>

      <div className="controls">
        <h3>Controls</h3>
        <div className="button-group">
          <button onClick={() => sendCommand('start')}>Start</button>
          <button onClick={() => sendCommand('pause')}>Pause</button>
          <button onClick={() => sendCommand('return_to_base')}>Return to Base</button>
          <button onClick={() => sendCommand('resume')}>Resume</button>
        </div>
      </div>

      <div className="telemetry-section">
        <h3>Recent Telemetry</h3>
        <table>
          <thead>
            <tr>
              <th>Time</th>
              <th>Battery</th>
              <th>Lat</th>
              <th>Lon</th>
              <th>Speed</th>
            </tr>
          </thead>
          <tbody>
            {telemetry.map((t, idx) => (
              <tr key={idx}>
                <td>{new Date(t.ts).toLocaleTimeString()}</td>
                <td>{t.battery?.toFixed(1)}%</td>
                <td>{t.latitude?.toFixed(6)}</td>
                <td>{t.longitude?.toFixed(6)}</td>
                <td>{t.speed?.toFixed(2)} m/s</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}

export default RobotDetail;
