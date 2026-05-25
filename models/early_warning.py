"""
Early Warning System - Evaluates health risk levels.
"""

from typing import Dict, List, Any, Optional
from datetime import datetime

class EarlyWarningSystem:
    """Evaluates vitals and anomaly data to provide early warnings."""

    def __init__(self):
        self._alerts: List[Dict[str, Any]] = []

    def evaluate(self, patient_id: str, vitals: Dict[str, Any], anomaly: Dict[str, Any]) -> Dict[str, Any]:
        """Evaluate readings and return warning level."""
        severity = "normal"
        message = "Vitals within normal range."

        if anomaly["is_anomaly"]:
            severity = "warning"
            message = "Anomaly detected: " + ", ".join([a["message"] for a in anomaly["anomalies"][:2]])
            if anomaly["risk_score"] > 0.6:
                severity = "high"
                message = "High risk anomaly detected: " + ", ".join([a["message"] for a in anomaly["anomalies"]])
            if anomaly["risk_score"] > 0.8:
                severity = "critical"
                message = "CRITICAL: Urgent intervention required."

        if severity != "normal":
            alert = {
                "alert_id": str(len(self._alerts) + 1),
                "patient_id": patient_id,
                "severity": severity,
                "message": message,
                "vitals": vitals,
                "created_at": datetime.now().isoformat(),
            }
            self._alerts.append(alert)
        
        return {"level": severity, "message": message}

    def get_alert_count(self) -> int:
        return len(self._alerts)

    def get_alerts(self, severity: Optional[str] = None, limit: int = 50) -> List[Dict]:
        alerts = self._alerts
        if severity:
            alerts = [a for a in alerts if a["severity"] == severity]
        return alerts[::-1][:limit]
