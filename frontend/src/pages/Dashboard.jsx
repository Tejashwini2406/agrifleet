import React, { useState, useEffect } from 'react';
import axios from 'axios';
import { Link } from 'react-router-dom';
import './Dashboard.css';

const API_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000';

function Dashboard() {
  const [robots, setRobots] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  useEffect(() => {
    fetchRobots();
    const interval = setInterval(fetchRobots, 5000); // Refresh every 5 seconds
    return () => clearInterval(interval);
  }, []);

  const fetchRobots = async () => {
    try {
      const token = localStorage.getItem('token');
      const response = await axios.get(`${API_URL}/api/robots`, {
        headers: { Authorization: `Bearer ${token}` },
      });
      console.log("Robots API response:", response.data);

      const robotsData = Array.isArray(response.data) ? response.data : response.data.robots || [];
      setRobots(robotsData);
      setLoading(false);
    } catch (err) {
      setError('Failed to fetch robots');
      setLoading(false);
    }
  };

  if (loading) return <div className="loading">Loading robots...</div>;
  if (error) return <div className="error">{error}</div>;

  return (
    <div className="dashboard">
      <h1>Robot Fleet Dashboard</h1>
      <div className="stats-grid">
        <div className="stat-card">
          <h3>Total Robots</h3>
          <p className="stat-value">{robots.length}</p>
        </div>
        <div className="stat-card">
          <h3>Online</h3>
          <p className="stat-value">{robots.filter(r => r.status === 'online').length}</p>
        </div>
        <div className="stat-card">
          <h3>Offline</h3>
          <p className="stat-value">{robots.filter(r => r.status === 'offline').length}</p>
        </div>
      </div>

      <div className="robots-grid">
        {robots.map((robot) => (
          <Link to={`/robot/${robot.id}`} key={robot.id} className="robot-card">
            <div className={`status-indicator ${robot.status}`}></div>
            <h3>{robot.name}</h3>
            <p>Serial: {robot.serial}</p>
            <p>Battery: {robot.battery ? `${robot.battery.toFixed(1)}%` : 'N/A'}</p>
            <p>Mode: {robot.mode || 'idle'}</p>
            <p className="last-seen">
              Last seen: {robot.last_seen ? new Date(robot.last_seen).toLocaleString() : 'Never'}
            </p>
          </Link>
        ))}
      </div>
    </div>
  );
}

export default Dashboard;
