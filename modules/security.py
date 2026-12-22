import json
from datetime import datetime


class SecurityDiagnostics:
    def __init__(self, adb_manager, fastboot_manager):
        self.adb = adb_manager
        self.fastboot = fastboot_manager

    def _get_property(self, name):
        result = self.adb.get_property(name)
        if result.get("success"):
            return result.get("stdout", "").strip()
        return "Unavailable"

    def adb_authorization(self):
        result = self.adb.devices()
        if not result.get("success"):
            return {
                "success": False,
                "status": "ADB unavailable",
                "details": result.get("stderr", "")
            }

        output = result.get("stdout", "")
        authorized = []
        unauthorized = []

        for line in output.splitlines():
            parts = line.split()
            if len(parts) >= 2 and parts[1] == "device":
                authorized.append(parts[0])
            elif len(parts) >= 2 and parts[1] == "unauthorized":
                unauthorized.append(parts[0])

        return {
            "success": True,
            "authorized": authorized,
            "unauthorized": unauthorized,
            "status": "Authorized" if authorized else "No authorized device"
        }

    def security_information(self):
        return {
            "brand": self._get_property("ro.product.brand"),
            "model": self._get_property("ro.product.model"),
            "android_version": self._get_property("ro.build.version.release"),
            "security_patch": self._get_property(
                "ro.build.version.security_patch"
            ),
            "verified_boot_state": self._get_property(
                "ro.boot.verifiedbootstate"
            ),
            "vbmeta_device_state": self._get_property(
                "ro.boot.vbmeta.device_state"
            ),
            "flash_locked": self._get_property("ro.boot.flash.locked"),
            "device_state": self._get_property("ro.boot.verifiedbootstate")
        }

    def fastboot_security(self):
        info = self.fastboot.device_info()
        if not info.get("success"):
            return {
                "success": False,
                "message": "Fastboot device not detected"
            }

        return {
            "success": True,
            "device_info": info.get("info", info)
        }

    def create_report(self):
        return {
            "tool": "NINJA PHOENIX #1",
            "report_type": "Android Security Diagnostics",
            "created_at": datetime.now().isoformat(),
            "adb_authorization": self.adb_authorization(),
            "security_information": self.security_information(),
            "note": (
                "Diagnostic report only. It does not extract passwords, "
                "patterns, PINs, or bypass device security."
            )
        }

    def export_report(self, output_path):
        try:
            report = self.create_report()

            with open(output_path, "w", encoding="utf-8") as file:
                json.dump(report, file, indent=4)

            return {
                "success": True,
                "path": str(output_path)
            }

        except Exception as error:
            return {
                "success": False,
                "error": str(error)
            }
          
