import pytest
from models.vitals import VitalSignsManager
from models.anomaly_detector import AnomalyDetector
from models.early_warning import EarlyWarningSystem
from iot.device_manager import DeviceManager


class TestVitalSignsManager:
    def test_record_and_retrieve(self):
        mgr = VitalSignsManager()
        mgr.record("p1", {"heart_rate": 72, "timestamp": "2025-01-01T00:00:00"})
        mgr.record("p1", {"heart_rate": 74, "timestamp": "2025-01-01T00:01:00"})
        readings = mgr.get_recent("p1", n=2)
        assert len(readings) == 2
        assert readings[-1]["heart_rate"] == 74

    def test_patient_count(self):
        mgr = VitalSignsManager()
        mgr.record("p1", {"heart_rate": 70})
        mgr.record("p2", {"heart_rate": 80})
        assert mgr.get_patient_count() == 2


class TestAnomalyDetector:
    def test_no_anomaly_normal_values(self):
        detector = AnomalyDetector()
        readings = [
            {"heart_rate": 72, "oxygen_saturation": 98, "temperature": 36.5},
            {"heart_rate": 74, "oxygen_saturation": 97, "temperature": 36.6},
            {"heart_rate": 73, "oxygen_saturation": 98, "temperature": 36.5},
        ]
        result = detector.detect(readings)
        assert not result["is_anomaly"]

    def test_detect_critical_oxygen(self):
        detector = AnomalyDetector()
        readings = [
            {"heart_rate": 72, "oxygen_saturation": 98, "temperature": 36.5},
            {"heart_rate": 74, "oxygen_saturation": 97, "temperature": 36.6},
            {"heart_rate": 73, "oxygen_saturation": 82, "temperature": 36.5},
        ]
        result = detector.detect(readings)
        assert result["is_anomaly"]
        assert any(a["type"] == "critical" for a in result["anomalies"])

    def test_detect_high_heart_rate(self):
        detector = AnomalyDetector()
        readings = [
            {"heart_rate": 72, "oxygen_saturation": 98},
            {"heart_rate": 74, "oxygen_saturation": 97},
            {"heart_rate": 160, "oxygen_saturation": 98},
        ]
        result = detector.detect(readings)
        assert result["is_anomaly"]


class TestEarlyWarningSystem:
    def test_normal_readings(self):
        ews = EarlyWarningSystem()
        anomaly = {"is_anomaly": False, "anomalies": [], "risk_score": 0.0}
        result = ews.evaluate("p1", {"heart_rate": 72}, anomaly)
        assert result["level"] == "normal"

    def test_high_warning(self):
        ews = EarlyWarningSystem()
        anomaly = {"is_anomaly": True, "anomalies": [{"message": "test"}], "risk_score": 0.7}
        result = ews.evaluate("p1", {"heart_rate": 180}, anomaly)
        assert result["level"] == "high"


class TestDeviceManager:
    def test_register_and_get(self):
        dm = DeviceManager()
        dm.register_device("dev1", "pulse_oximeter", "patient1")
        status = dm.get_status("dev1")
        assert status is not None
        assert status["status"] == "active"
        assert status["patient_id"] == "patient1"
