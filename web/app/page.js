"use client";

import Sidebar from './components/Sidebar';
import LiveMap from './components/LiveMap';
import SOSFeed from './components/SOSFeed';
import StatCards from './components/StatCards';
import { useState, useEffect, useRef } from 'react';
import { io } from 'socket.io-client';

const BACKEND_URL = process.env.NEXT_PUBLIC_BACKEND_URL || "http://localhost:8000";

export default function Dashboard() {
  const [tourists, setTourists] = useState([]);
  const [sosAlerts, setSosAlerts] = useState([]);
  const [connected, setConnected] = useState(false);
  const socketRef = useRef(null);

  // ── Initialize mock data ─────────────────────────────────────────────
  useEffect(() => {
    setTourists([
      { id: 'T-9912', lat: 27.5025, lng: 92.1122, risk: 85 },
      { id: 'T-8834', lat: 27.3867, lng: 88.8333, risk: 40 },
      { id: 'T-7721', lat: 25.2725, lng: 91.7320, risk: 62 },
      { id: 'T-6653', lat: 27.9833, lng: 88.7167, risk: 30 },
    ]);
  }, []);

  // ── Socket.IO Connection ─────────────────────────────────────────────
  useEffect(() => {
    const socket = io(BACKEND_URL, {
      path: "/ws/socket.io",
      transports: ["websocket", "polling"],
      reconnection: true,
      reconnectionAttempts: 10,
      reconnectionDelay: 2000,
    });

    socketRef.current = socket;

    socket.on("connect", () => {
      console.log("🔌 Connected to Sentrix v2 Command Center");
      setConnected(true);
    });

    socket.on("disconnect", () => {
      console.log("🔌 Disconnected from Sentrix v2");
      setConnected(false);
    });

    socket.on("server_message", (data) => {
      console.log("📡 Server:", data.message);
    });

    // ── Listen for real-time SOS alerts ────────────────────────────
    socket.on("new_sos_alert", (data) => {
      console.log("🚨 NEW SOS ALERT RECEIVED:", data);

      const newAlert = {
        id: data.id,
        touristId: data.tourist_id,
        lat: data.latitude,
        lng: data.longitude,
        battery: data.battery_level,
        sosType: data.sos_type,
        riskScore: data.risk_score,
        nearestUnit: data.nearest_unit,
        time: "Just now",
        status: "critical",
      };

      // Prepend the new alert (newest first)
      setSosAlerts(prev => [newAlert, ...prev]);

      // Also add / update the tourist marker on the map with high risk
      setTourists(prev => {
        const existing = prev.find(t => t.id === data.tourist_id);
        if (existing) {
          return prev.map(t => t.id === data.tourist_id ? { ...t, risk: data.risk_score } : t);
        }
        return [...prev, { id: data.tourist_id, lat: data.latitude, lng: data.longitude, risk: data.risk_score }];
      });
    });

    // ── Listen for location updates ───────────────────────────────
    socket.on("location_update", (data) => {
      setTourists(prev =>
        prev.map(t =>
          t.id === data.tourist_id
            ? { ...t, lat: data.latitude, lng: data.longitude, risk: data.risk_score }
            : t
        )
      );
    });

    // ── Listen for anomaly alerts ─────────────────────────────────
    socket.on("anomaly_detected", (data) => {
      console.warn("⚠️ ANOMALY:", data);
    });

    // Cleanup on unmount
    return () => {
      socket.disconnect();
    };
  }, []);

  return (
    <main className="dashboard-container">
      {/* Left Sidebar */}
      <Sidebar connected={connected} />

      {/* Center Main Content */}
      <div className="main-content">
        <StatCards 
          touristsCount={tourists.length} 
          sosCount={sosAlerts.filter(a => a.status === 'critical').length}
          connected={connected}
        />
        
        <div className="map-container glass-panel">
          <LiveMap tourists={tourists} />
        </div>
      </div>

      {/* Right SOS Feed */}
      <SOSFeed alerts={sosAlerts} />
    </main>
  );
}
