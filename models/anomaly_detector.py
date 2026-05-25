"""
Anomaly Detector - Detects anomalous vital signs readings.
Uses statistical methods (Z-score, IQR) for real-time anomaly detection.
"""

import math
import logging
from typing import Dict, List, Any, Optional

logger = logging.getLogger(__name__)


class AnomalyDetector:
    """Detects anomalies in vital signs data using statistical methods."""

    VITAL_RANGES = {
        "heart_rate": {"normal_min": 60, "normal_max": 100, "critical_low": 40, "critical_high": 150},
        "blood_pressure_systolic": {"normal_min": 90, "normal_max": 140, "critical_low": 70, "critical_high": 180},
        "blood_pressure_diastolic": {"normal_min": 60, "normal_max": 90, "critical_low": 40, "critical_high": 120},
        "oxygen_saturation": {"normal_min": 95, "normal_max": 100, "critical_low": 85, "critical_high": 101},
        "temperature": {"normal_min": 36.1, "normal_max": 37.5, "critical_low": 35.0, "critical_high": 40.0},
        "respiratory_rate": {"normal_min": 12, "normal_max": 20, "critical_low": 8, "critical_high": 30},
    }

    def __init__(self, z_score_threshold: float = 2.5):
        self.z_score_threshold = z_score_threshold

    def detect(self, readings: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Detect anomalies in a set of readings."""
        if len(readings) < 2:
            return {"is_anomaly": False, "anomalies": [], "method": "insufficient_data"}

        latest = readings[-1]
        anomalies = []
        risk_score = 0.0

        # Method 1: Range-based detection (always available)
        for vital, ranges in self.VITAL_RANGES.items():
            value = latest.get(vital)
            if value is None:
                continue
            if value < ranges["critical_low"] or value > ranges["critical_high"]:
                anomalies.append({
                    "vital": vital,
                    "value": value,
                    "type": "critical",
                    "message": f"{vital} at critical level: {value}",
                })
                risk_score += 0.4
            elif value < ranges["normal_min"] or value > ranges["normal_max"]:
                anomalies.append({
                    "vital": vital,
                    "value": value,
                    "type": "warning",
                    "message": f"{vital} outside normal range: {value}",
                })
                risk_score += 0.15

        # Method 2: Statistical anomaly detection (requires enough data points)
        if len(readings) >= 3:
            for vital in self.VITAL_RANGES:
                values = [r.get(vital) for r in readings if r.get(vital) is not None]
                if len(values) >= 3:
                    stat_anomaly = self._z_score_check(values[-1], values[:-1], vital)
                    if stat_anomaly:
                        anomalies.append(stat_anomaly)
                        risk_score += 0.2

        # Method 3: Rate of change detection
        if len(readings) >= 2:
            rate_anomalies = self._check_rate_of_change(readings[-2], readings[-1])
            anomalies.extend(rate_anomalies)
            risk_score += 0.1 * len(rate_anomalies)

        return {
            "is_anomaly": len(anomalies) > 0,
            "anomaly_count": len(anomalies),
            "anomalies": anomalies,
            "risk_score": min(1.0, round(risk_score, 2)),
            "method": "statistical",
        }

    def _z_score_check(self, value: float, historical: List[float], vital: str) -> Optional[Dict]:
        """Check if a value is a statistical outlier using Z-score."""
        mean = sum(historical) / len(historical)
        variance = sum((x - mean) ** 2 for x in historical) / len(historical)
        std_dev = math.sqrt(variance) if variance > 0 else 0

        if std_dev == 0:
            return None

        z_score = abs(value - mean) / std_dev

        if z_score > self.z_score_threshold:
            return {
                "vital": vital,
                "value": value,
                "z_score": round(z_score, 2),
                "type": "statistical_outlier",
                "message": f"{vital} statistically anomalous (z={z_score:.2f})",
            }
        return None

    def _check_rate_of_change(self, prev: Dict, current: Dict) -> List[Dict]:
        """Check for sudden changes between consecutive readings."""
        anomalies = []
        for vital, ranges in self.VITAL_RANGES.items():
            prev_val = prev.get(vital)
            curr_val = current.get(vital)
            if prev_val is None or curr_val is None:
                continue

            range_size = ranges["normal_max"] - ranges["normal_min"]
            if range_size == 0:
                continue

            change = abs(curr_val - prev_val) / range_size
            if change > 0.3:  # More than 30% of normal range changed in one reading
                anomalies.append({
                    "vital": vital,
                    "value": curr_val,
                    "previous": prev_val,
                    "change_percent": round(change * 100, 1),
                    "type": "rapid_change",
                    "message": f"{vital} changed rapidly: {prev_val} -> {curr_val} ({change*100:.0f}%)",
                })
        return anomalies
