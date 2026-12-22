import platform
import subprocess
from serial.tools import list_ports

from config import CREATE_NO_WINDOW, DEFAULT_TIMEOUT


class USBDiagnostics:

    def scan_com_ports(self):
        """Detect available serial and COM ports."""

        devices = []

        for port in list_ports.comports():
            devices.append({
                "port": port.device,
                "description": port.description,
                "hardware_id": port.hwid,
                "manufacturer": port.manufacturer or "Unknown",
                "product": port.product or "Unknown",
                "serial_number": port.serial_number or "Unknown",
                "vid": (
                    f"{port.vid:04X}"
                    if port.vid is not None else "Unknown"
                ),
                "pid": (
                    f"{port.pid:04X}"
                    if port.pid is not None else "Unknown"
                ),
            })

        return devices

    def scan_windows_usb(self):
        """Inspect USB devices using Windows PnP."""

        if platform.system() != "Windows":
            return {
                "success": False,
                "output": "Windows PnP inspection requires Windows."
            }

        script = (
            "Get-PnpDevice -PresentOnly | "
            "Where-Object { $_.InstanceId -like 'USB*' } | "
            "Select-Object Status,Class,FriendlyName,InstanceId | "
            "Format-List | Out-String"
        )

        try:
            result = subprocess.run(
                [
                    "powershell.exe",
                    "-NoProfile",
                    "-NonInteractive",
                    "-Command",
                    script
                ],
                capture_output=True,
                text=True,
                errors="replace",
                timeout=DEFAULT_TIMEOUT,
                creationflags=CREATE_NO_WINDOW
            )

            return {
                "success": result.returncode == 0,
                "output": result.stdout.strip(),
                "error": result.stderr.strip()
            }

        except subprocess.TimeoutExpired:
            return {
                "success": False,
                "output": "USB scan timed out."
            }

        except OSError as error:
            return {
                "success": False,
                "output": str(error)
            }

    def scan_problem_devices(self):
        """Find present Windows devices with reported problems."""

        if platform.system() != "Windows":
            return {
                "success": False,
                "output": "Windows required."
            }

        script = (
            "Get-PnpDevice -PresentOnly | "
            "Where-Object { $_.Status -ne 'OK' } | "
            "Select-Object Status,Class,FriendlyName,InstanceId | "
            "Format-List | Out-String"
        )

        try:
            result = subprocess.run(
                [
                    "powershell.exe",
                    "-NoProfile",
                    "-NonInteractive",
                    "-Command",
                    script
                ],
                capture_output=True,
                text=True,
                errors="replace",
                timeout=DEFAULT_TIMEOUT,
                creationflags=CREATE_NO_WINDOW
            )

            return {
                "success": result.returncode == 0,
                "output": result.stdout.strip() or "No problem devices reported.",
                "error": result.stderr.strip()
            }

        except (OSError, subprocess.TimeoutExpired) as error:
            return {
                "success": False,
                "output": str(error)
            }

    def diagnose_usb(self):
        """Collect USB and COM diagnostic information."""

        com_devices = self.scan_com_ports()
        usb_result = self.scan_windows_usb()
        problem_result = self.scan_problem_devices()

        return {
            "com_devices": com_devices,
            "usb_devices": usb_result,
            "problem_devices": problem_result,
            "diagnosis": self._make_diagnosis(
                com_devices,
                usb_result,
                problem_result
            )
        }

    def _make_diagnosis(
        self,
        com_devices,
        usb_result,
        problem_result
    ):

        findings = []

        if not com_devices:
            findings.append(
                "No serial COM ports detected."
            )
        else:
            findings.append(
                f"{len(com_devices)} COM port(s) detected."
            )

        if not usb_result.get("success"):
            findings.append(
                "USB enumeration inspection unavailable."
            )

        problem_text = problem_result.get("output", "")

        if (
            problem_result.get("success")
            and problem_text
            and "No problem devices reported" not in problem_text
        ):
            findings.append(
                "Windows reports one or more device problems. "
                "Inspect the device details."
            )

        findings.append(
            "Unknown USB Device may indicate a descriptor, "
            "cable, connector, power, driver or hardware problem."
        )

        findings.append(
            "Software cannot force USB enumeration when the "
            "device fails at the hardware level."
        )

        return findings
