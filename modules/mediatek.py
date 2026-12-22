import time
from serial.tools import list_ports


class MediaTekDiagnostics:
    """
    Safe MediaTek USB and COM port diagnostics.
    Detects possible MediaTek Preloader/BROM interfaces.
    """

    MTK_VID = "0E8D"

    def __init__(self):
        self.last_scan = []

    def scan_ports(self):
        """Scan available serial ports for MediaTek devices."""
        devices = []

        try:
            ports = list_ports.comports()

            for port in ports:
                vid = port.vid
                pid = port.pid

                vid_hex = f"{vid:04X}" if vid is not None else "N/A"
                pid_hex = f"{pid:04X}" if pid is not None else "N/A"

                is_mtk = vid_hex == self.MTK_VID

                device = {
                    "port": port.device,
                    "description": port.description or "Unknown device",
                    "manufacturer": port.manufacturer or "Unknown",
                    "vid": vid_hex,
                    "pid": pid_hex,
                    "serial_number": port.serial_number or "N/A",
                    "is_mediatek": is_mtk,
                    "status": (
                        "Possible MediaTek interface"
                        if is_mtk else "Other USB/COM device"
                    )
                }

                devices.append(device)

        except Exception as error:
            return {
                "success": False,
                "message": str(error),
                "devices": []
            }

        self.last_scan = devices

        return {
            "success": True,
            "message": f"Found {len(devices)} COM port(s).",
            "devices": devices
        }

    def get_mediatek_devices(self):
        """Return only devices matching MediaTek USB vendor ID."""
        result = self.scan_ports()

        if not result["success"]:
            return result

        mtk_devices = [
            device for device in result["devices"]
            if device["is_mediatek"]
        ]

        return {
            "success": True,
            "message": f"Found {len(mtk_devices)} possible MediaTek device(s).",
            "devices": mtk_devices
        }

    def get_device_report(self):
        """Create a readable diagnostic report."""
        result = self.scan_ports()

        if not result["success"]:
            return result["message"]

        lines = [
            "NINJA PHOENIX #1 - MTK DIAGNOSTICS",
            "=" * 42,
            f"Scan time: {time.strftime('%Y-%m-%d %H:%M:%S')}",
            f"Total COM ports: {len(result['devices'])}",
            ""
        ]

        if not result["devices"]:
            lines.append("No COM ports detected.")
        else:
            for index, device in enumerate(result["devices"], 1):
                lines.extend([
                    f"Device {index}:",
                    f"Port: {device['port']}",
                    f"Description: {device['description']}",
                    f"Manufacturer: {device['manufacturer']}",
                    f"VID: {device['vid']}",
                    f"PID: {device['pid']}",
                    f"Status: {device['status']}",
                    "-" * 35
                ])

        lines.extend([
            "",
            "Note: VID 0E8D is commonly associated with MediaTek.",
            "Detection does not confirm BROM or Preloader mode."
        ])

        return "\n".join(lines)

    def check_connection(self):
        """Check whether a possible MediaTek interface is visible."""
        result = self.get_mediatek_devices()

        if not result["success"]:
            return False

        return len(result["devices"]) > 0
