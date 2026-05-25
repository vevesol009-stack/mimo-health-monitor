"""
MiMo Health Monitor - Main Application
IoT-based healthcare monitoring using MiMo v2.5 Pro
"""

import os
import uuid
import logging
from datetime import datetime
from typing import Optional, List, Dict, Any

from fastapi import FastAPI, HTTPException, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from models.vitals import VitalSignsManager
from models.anomaly_detector import AnomalyDetector
from models.early_warning import EarlyWarningSystem
from iot.device_manager import DeviceManager
from utils.mimo_client import MiMoClient

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(
    title="MiMo Health Monitor",
    description="IoT healthcare monitoring with AI anomaly detection",
    version="2.5.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

vitals_manager = VitalSignsManager()
anomaly_detector = AnomalyDetector()
early_warning = EarlyWarningSystem()
device_manager = DeviceManager()
mimo_client = MiMoClient()


class VitalReading(BaseModel):
    patient_id: str
    device_id: str
    timestamp: Optional[str] = None
    heart_rate: Optional[float] = None
    blood_pressure_systolic: Optional[float] = None
    blood_pressure_diastolic: Optional[float] = None
    oxygen_saturation: Optional[float] = None
    temperature: Optional[float] = None
    respiratory_rate: Optional[float] = None


class AlertResponse(BaseModel):
    alert_id: str
    patient_id: str
    severity: str
    message: str
    vitals: Dict[str, Any]
    created_at: str


class HealthResponse(BaseModel):
    status: str
    version: str
    uptime_seconds: float
    active_patients: int
    alerts_generated: int
    model_version: str


start_time = datetime.now()


@app.get("/health", response_model=HealthResponse)
async def health_check():
    return HealthResponse(
        status="healthy",
        version="2.5.0",
        uptime_seconds=(datetime.now() - start_time).total_seconds(),
        active_patients=vitals_manager.get_patient_count(),
        alerts_generated=early_warning.get_alert_count(),
        model_version="mimo-v2.5-pro",
    )


@app.post("/api/v1/vitals", response_model=Dict[str, Any])
async def submit_vitals(reading: VitalReading):
    """Submit a vital signs reading."""
    timestamp = reading.timestamp or datetime.now().isoformat()
    reading.timestamp = timestamp

    # Store reading
    vitals_manager.record(reading.patient_id, reading.dict())

    # Check for anomalies
    recent_readings = vitals_manager.get_recent(reading.patient_id, n=10)
    anomaly_result = anomaly_detector.detect(recent_readings)

    # Early warning check
    warning = early_warning.evaluate(reading.patient_id, reading.dict(), anomaly_result)

    response = {
        "status": "accepted",
        "patient_id": reading.patient_id,
        "timestamp": timestamp,
        "anomaly_detected": anomaly_result["is_anomaly"],
        "warning_level": warning["level"],
    }

    if warning["level"] in ["high", "critical"]:
        response["alert"] = warning
        logger.warning(f"ALERT: Patient {reading.patient_id} - {warning['message']}")

    return response


@app.get("/api/v1/patients/{patient_id}/vitals")
async def get_patient_vitals(patient_id: str, n: int = 50):
    """Get recent vital signs for a patient."""
    readings = vitals_manager.get_recent(patient_id, n=n)
    if not readings:
        raise HTTPException(status_code=404, detail="No readings found for patient")
    return {"patient_id": patient_id, "count": len(readings), "readings": readings}


@app.get("/api/v1/patients/{patient_id}/trend")
async def get_patient_trend(patient_id: str, hours: int = 24):
    """Get vital signs trend for a patient."""
    trend = vitals_manager.get_trend(patient_id, hours=hours)
    return {"patient_id": patient_id, "hours": hours, "trend": trend}


@app.get("/api/v1/alerts")
async def get_alerts(severity: Optional[str] = None, limit: int = 50):
    """Get recent alerts."""
    alerts = early_warning.get_alerts(severity=severity, limit=limit)
    return {"count": len(alerts), "alerts": alerts}


@app.post("/api/v1/devices/register")
async def register_device(device_id: str, device_type: str, patient_id: str):
    """Register a new IoT device."""
    device_manager.register_device(device_id, device_type, patient_id)
    return {"status": "registered", "device_id": device_id, "patient_id": patient_id}


@app.get("/api/v1/devices/{device_id}/status")
async def get_device_status(device_id: str):
    """Get device status."""
    status = device_manager.get_status(device_id)
    if not status:
        raise HTTPException(status_code=404, detail="Device not found")
    return status


@app.websocket("/ws/vitals/{patient_id}")
async def websocket_vitals(websocket: WebSocket, patient_id: str):
    """WebSocket endpoint for real-time vital signs streaming."""
    await websocket.accept()
    try:
        while True:
            data = await websocket.receive_json()
            reading = VitalReading(patient_id=patient_id, **data)
            result = await submit_vitals(reading)
            await websocket.send_json(result)
    except WebSocketDisconnect:
        logger.info(f"WebSocket disconnected for patient {patient_id}")


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8002)
