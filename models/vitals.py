"""
Vital Signs Manager - Manages patient vital signs data.
"""

from collections import defaultdict, deque
from datetime import datetime, timedelta
from typing import Dict, List, Any, Optional

class VitalSignsManager:
    """Manages storage and retrieval of vital signs readings."""

    def __init__(self, max_readings_per_patient: int = 1000):
        self._readings: Dict[str, deque] = defaultdict(
            lambda: deque(maxlen=max_readings_per_patient)
        )

    def record(self, patient_id: str, reading: Dict[str, Any]) -> None:
        """Record a vital signs reading for a patient."""
        if "timestamp" not in reading:
            reading["timestamp"] = datetime.now().isoformat()
        self._readings[patient_id].append(reading)

    def get_recent(self, patient_id: str, n: int = 50) -> List[Dict[str, Any]]:
        """Get the N most recent readings."""
        readings = list(self._readings.get(patient_id, []))
        return readings[-n:]

    def get_trend(self, patient_id: str, hours: int = 24) -> Dict[str, Any]:
        """Get trend analysis for a patient over a time window."""
        cutoff = datetime.now() - timedelta(hours=hours)
        readings = self._readings.get(patient_id, [])
        
        filtered = []
        for r in readings:
            try:
                ts = datetime.fromisoformat(r.get("timestamp", ""))
                if ts >= cutoff:
                    filtered.append(r)
            except (ValueError, TypeError):
                filtered.append(r)  # Include if timestamp parsing fails

        if not filtered:
            return {"message": "No data in specified time window", "data_points": 0}

        # Calculate trends for each metric
        metrics = ["heart_rate", "oxygen_saturation", "temperature", "respiratory_rate"]
        trend_data = {}
        for metric in metrics:
            values = [r.get(metric) for r in filtered if r.get(metric) is not None]
            if len(values) >= 2:
                trend_data[metric] = {
                    "latest": values[-1],
                    "earliest": values[0],
                    "mean": round(sum(values) / len(values), 2),
                    "min": min(values),
                    "max": max(values),
                    "trend": "increasing" if values[-1] > values[0] else "decreasing" if values[-1] < values[0] else "stable",
                    "data_points": len(values),
                }

        return {"hours": hours, "data_points": len(filtered), "metrics": trend_data}

    def get_patient_count(self) -> int:
        """Get the number of active patients."""
        return len(self._readings)

    def get_all_patients(self) -> List[str]:
        """Get list of all patient IDs."""
        return list(self._readings.keys())
