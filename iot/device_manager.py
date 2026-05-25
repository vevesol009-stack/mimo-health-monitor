"""
Device Manager - Manages IoT medical devices.
"""

from typing import Dict, Any, Optional
from datetime import datetime

class DeviceManager:
    """Manages IoT medical devices."""

    def __init__(self):
        self._devices: Dict[str, Dict[str, Any]] = {}

    def register_device(self, device_id: str, device_type: str, patient_id: str) -> None:
        """Register a new IoT device."""
        self._devices[device_id] = {
            "device_id": device_id,
            "device_type": device_type,
            "patient_id": patient_id,
            "status": "active",
            "registered_at": datetime.now().isoformat(),
            "last_seen": datetime.now().isoformat(),
        }

    def get_status(self, device_id: str) -> Optional[Dict[str, Any]]:
        """Get device status."""
        return self._devices.get(device_id)

    def update_status(self, device_id: str, status: str) -> None:
        """Update device status (e.g., active, offline, error)."""
        if device_id in self._devices:
            self._devices[device_id]["status"] = status
            self._devices[device_id]["last_seen"] = datetime.now().isoformat()

    def get_all_devices(self) -> Dict[str, Dict[str, Any]]:
        """Get all registered devices."""
        return self._devices
