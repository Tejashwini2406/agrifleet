import React, { useState, useEffect } from 'react';
import axios from 'axios';
import './Detections.css';

const API_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000';

function Detections() {
  const [detections, setDetections] = useState([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    fetchDetections();
  }, []);

  const fetchDetections = async () => {
    try {
      const token = localStorage.getItem('token');
      const response = await axios.get(`${API_URL}/api/detections?limit=50`, {
        headers: { Authorization: `Bearer ${token}` },
      });
      setDetections(response.data);
      setLoading(false);
    } catch (err) {
      console.error('Failed to fetch detections:', err);
      setLoading(false);
    }
  };

  if (loading) return <div className="loading">Loading detections...</div>;

  return (
    <div className="detections">
      <h1>Fruit Detections</h1>
      <div className="detections-grid">
        {detections.map((detection) => (
          <div key={detection.id} className="detection-card">
            <div className="detection-image">
              {detection.img_url ? (
                <img src={detection.img_url} alt={detection.class} />
              ) : (
                <div className="placeholder">No Image</div>
              )}
            </div>
            <div className="detection-info">
              <h4>{detection.class}</h4>
              <p>Confidence: {(detection.confidence * 100).toFixed(1)}%</p>
              <p>Time: {new Date(detection.ts).toLocaleString()}</p>
              <p>Location: {detection.latitude?.toFixed(5)}, {detection.longitude?.toFixed(5)}</p>
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}

export default Detections;
