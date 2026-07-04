# 🛡️ Sentrix v2 — AI-Powered Tourist Safety Platform

> Built for **SIH 2025 · Problem Statement SIH25002** — Ministry of Development of North Eastern Region (MoDoNER)

## Overview

Sentrix is a real-time tourist safety monitoring and incident response system that uses AI/ML to predict risks, detect anomalies, and enable instant emergency response across Northeast India.

## Architecture

| Component | Tech Stack | Location |
|-----------|-----------|----------|
| **Backend API** | FastAPI, SQLAlchemy, Socket.IO | `backend/` |
| **Mobile App** | Flutter, Riverpod, Dio | `mobile/` |
| **Authority Dashboard** | Next.js, React, Leaflet | `web/` |

## Key Features

- 🆔 Blockchain-based Digital Tourist ID
- 📍 Real-time GPS Tracking + Geo-Fencing (20 real danger zones)
- 🤖 AI/ML Risk Scoring (Random Forest) + Anomaly Detection (Isolation Forest)
- 🚨 4-Layer SOS Emergency System (REST → SMS → Offline → Emergency)
- 🖥️ Real-time Authority Command Center (Socket.IO)
- ⛓️ Tamper-proof Blockchain Audit Trail
- 🔒 DPDP-compliant Privacy Controls (AES-128 + SHA-256)

## Quick Start

### Backend
```bash
cd backend
cp .env.example .env  # Edit with your values
pip install -r requirements.txt
uvicorn app.main:app --reload
```

### Web Dashboard
```bash
cd web
npm install
npm run dev
```

### Mobile App
```bash
cd mobile
flutter pub get
flutter run
```

## Security

- Passwords hashed with **bcrypt**
- PII encrypted with **Fernet AES-128-CBC**
- Emails hashed with **SHA-256**
- JWT authentication with configurable expiry
- OWASP security headers enforced
- Swagger UI disabled in production
- CORS restricted to allowed origins only

## License

MIT
