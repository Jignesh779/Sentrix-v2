"use client";

import { useEffect } from 'react';
import { MapContainer, TileLayer, Marker, Popup, Circle } from 'react-leaflet';
import L from 'leaflet';
import 'leaflet/dist/leaflet.css';

// Fix Leaflet's default icon path issues in Next.js
delete L.Icon.Default.prototype._getIconUrl;
L.Icon.Default.mergeOptions({
  iconRetinaUrl: 'https://cdnjs.cloudflare.com/ajax/libs/leaflet/1.9.4/images/marker-icon-2x.png',
  iconUrl: 'https://cdnjs.cloudflare.com/ajax/libs/leaflet/1.9.4/images/marker-icon.png',
  shadowUrl: 'https://cdnjs.cloudflare.com/ajax/libs/leaflet/1.9.4/images/marker-shadow.png',
});

// Create a custom red icon for SOS / High Risk
const dangerIcon = new L.Icon({
  iconUrl: 'https://raw.githubusercontent.com/pointhi/leaflet-color-markers/master/img/marker-icon-2x-red.png',
  shadowUrl: 'https://cdnjs.cloudflare.com/ajax/libs/leaflet/1.9.4/images/marker-shadow.png',
  iconSize: [25, 41],
  iconAnchor: [12, 41],
  popupAnchor: [1, -34],
  shadowSize: [41, 41]
});

export default function MapComponent({ tourists }) {
  // Center on Northeast India (Sela Pass area)
  const mapCenter = [27.5025, 92.1122];

  return (
    <MapContainer 
      center={mapCenter} 
      zoom={11} 
      style={{ height: '100%', width: '100%' }}
      zoomControl={false}
    >
      <TileLayer
        attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors'
        url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"
      />
      
      {/* Danger Zone Overlay (Example: Sela Pass) */}
      <Circle 
        center={[27.5025, 92.1122]} 
        radius={5000} 
        pathOptions={{ color: '#ef4444', fillColor: '#ef4444', fillOpacity: 0.2 }}
      />
      
      {tourists.map(tourist => (
        <Marker 
          key={tourist.id} 
          position={[tourist.lat, tourist.lng]}
          icon={tourist.risk > 50 ? dangerIcon : new L.Icon.Default()}
        >
          <Popup>
            <strong>{tourist.id}</strong><br />
            Risk Score: {tourist.risk}
          </Popup>
        </Marker>
      ))}
    </MapContainer>
  );
}
