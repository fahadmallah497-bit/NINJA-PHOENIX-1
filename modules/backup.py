import shutil
import subprocess
from pathlib import Path
from datetime import datetime

from config import CREATE_NO_WINDOW, LONG_TIMEOUT


class BackupManager:
    """Authorized Android backup and diagnostic export."""

    def __init__(self, adb_manager):
        self.adb = adb_manager

    def check_device(self):
        result = self.adb.devices()

        if not result.get("success"):
            return {
                "success": False,
                "message": result.get("stderr", "ADB unavailable")
            }

        devices = [
            line.split()[0]
            for line in result.get("stdout", "").splitlines()
            if len(line.split()) >= 2
            and line.split()[1] == "device"
        ]

        return {
            "success": bool(devices),
            "devices": devices,
            "message": (
                "Authorized device detected."
                if devices else "No authorized ADB device."
            )
        }

    def export_device_information(self, output_directory):
        """Export readable device properties."""

        destination = Path(output_directory)
        destination.mkdir(parents=True, exist_ok=True)

        properties = {
            "model": "ro.product.model",
            "brand": "ro.product.brand",
            "manufacturer": "ro.product.manufacturer",
            "android_version": "ro.build.version.release",
            "security_patch": "ro.build.version.security_patch",
            "build_number": "ro.build.display.id"
        }

        report = {
            "application": "NINJA PHOENIX #1",
            "created": datetime.now().isoformat(),
            "device": {}
        }

        for name, prop in properties.items():
            result = self.adb.run([
                "shell", "getprop", prop
            ])

            report["device"][name] = (
                result.get("stdout", "").strip()
                if result.get("success") else "Unavailable"
            )

        output_file = destination / (
            "device_report_"
            + datetime.now().strftime("%Y%m%d_%H%M%S")
            + ".txt"
        )

        with output_file.open("w", encoding="utf-8") as file:
            file.write("NINJA PHOENIX #1 DEVICE REPORT\n")
            file.write("=" * 40 + "\n")

            for key, value in report["device"].items():
                file.write(f"{key}: {value}\n")

        return {
            "success": True,
            "path": str(output_file),
            "report": report
        }

    def export_logcat(self, output_directory):
        """Export Android diagnostic logs."""

        destination = Path(output_directory)
        destination.mkdir(parents=True, exist_ok=True)

        result = self.adb.logcat()

        if not result.get("success"):
            return {
                "success": False,
                "error": result.get("stderr", "Log export failed.")
            }

        output_file = destination / (
            "android_logcat_"
            + datetime.now().strftime("%Y%m%d_%H%M%S")
            + ".txt"
        )

        output_file.write_text(
            result.get("stdout", ""),
            encoding="utf-8",
            errors="replace"
        )

        return {
            "success": True,
            "path": str(output_file)
        }

    def backup_selected_files(self, remote_path, local_path):
        """Copy an explicitly selected readable device file."""

        if not remote_path.startswith("/sdcard/"):
            return {
                "success": False,
                "error": "Only explicitly selected shared-storage files are supported."
            }

        if ".." in Path(remote_path).parts:
            return {
                "success": False,
                "error": "Invalid remote path."
            }

        destination = Path(local_path)
        destination.parent.mkdir(parents=True, exist_ok=True)

        result = self.adb.run([
            "pull",
            remote_path,
            str(destination)
        ], timeout=LONG_TIMEOUT)

        return {
            "success": result.get("success", False),
            "output": result.get("stdout", ""),
            "error": result.get("stderr", ""),
            "path": str(destination)
        }

    def check_local_backup_tools(self):
        """Check optional local archive utilities."""

        return {
            "adb_available": self.adb.available,
            "zip_available": shutil.which("zip") is not None,
            "note": (
                "ADB does not provide universal full-data backup "
                "for modern Android devices. App-private data, "
                "locked-device data and protected partitions "
                "may be inaccessible."
            )
        }
        
