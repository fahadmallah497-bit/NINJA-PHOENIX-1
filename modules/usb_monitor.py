
import platform
import subprocess
import threading
import time

from datetime import datetime


class USBMonitor:
    def __init__(self, poll_interval=3):
        self.poll_interval = max(1, poll_interval)
        self._running = False
        self._thread = None
        self._stop_event = threading.Event()
        self._previous_devices = set()

    def _run_powershell(self, command):
        if platform.system() != "Windows":
            return ""

        try:
            result = subprocess.run(
                [
                    "powershell",
                    "-NoProfile",
                    "-NonInteractive",
                    "-Command",
                    command
                ],
                capture_output=True,
                text=True,
                timeout=15,
                creationflags=getattr(
                    subprocess,
                    "CREATE_NO_WINDOW",
                    0
                )
            )
            return result.stdout.strip()

        except (subprocess.SubprocessError, OSError):
            return ""

    def get_usb_devices(self):
        command = (
            "Get-PnpDevice -PresentOnly | "
            "Where-Object { $_.InstanceId -like 'USB*' "
            "-or $_.InstanceId -like 'USB\\*' } | "
            "Select-Object Status,Class,FriendlyName,InstanceId | "
            "ConvertTo-Json -Compress"
        )

        output = self._run_powershell(command)

        if not output:
            return []

        try:
            import json

            data = json.loads(output)

            if isinstance(data, dict):
                data = [data]

            return data if isinstance(data, list) else []

        except (ValueError, TypeError):
            return []

    def get_snapshot(self):
        devices = self.get_usb_devices()

        snapshot = {}

        for device in devices:
            instance_id = device.get("InstanceId", "")

            if not instance_id:
                continue

            snapshot[instance_id] = {
                "name": device.get("FriendlyName", "Unknown device"),
                "class": device.get("Class", "Unknown"),
                "status": device.get("Status", "Unknown")
            }

        return snapshot

    def scan_changes(self):
        current = self.get_snapshot()
        current_ids = set(current.keys())

        connected = current_ids - self._previous_devices
        disconnected = self._previous_devices - current_ids

        events = []

        for device_id in connected:
            events.append({
                "event": "CONNECTED",
                "device_id": device_id,
                "device": current[device_id],
                "time": datetime.now().isoformat(timespec="seconds")
            })

        for device_id in disconnected:
            events.append({
                "event": "DISCONNECTED",
                "device_id": device_id,
                "device": {},
                "time": datetime.now().isoformat(timespec="seconds")
            })

        self._previous_devices = current_ids

        return events

    def start(self, callback):
        if self._running:
            return False

        self._stop_event.clear()
        self._previous_devices = set(self.get_snapshot().keys())
        self._running = True

        def monitor_loop():
            while not self._stop_event.is_set():
                try:
                    for event in self.scan_changes():
                        if callable(callback):
                            callback(event)
                except Exception as error:
                    if callable(callback):
                        callback({
                            "event": "ERROR",
                            "message": str(error),
                            "time": datetime.now().isoformat(
                                timespec="seconds"
                            )
                        })

                self._stop_event.wait(self.poll_interval)

            self._running = False

        self._thread = threading.Thread(
            target=monitor_loop,
            daemon=True,
            name="NinjaPhoenixUSBMonitor"
        )
        self._thread.start()

        return True

    def stop(self):
        if not self._running:
            return False

        self._stop_event.set()

        if self._thread and self._thread.is_alive():
            self._thread.join(timeout=2)

        self._running = False
        return True

    def is_running(self):
        return self._running
        
