import subprocess
import shutil
from pathlib import Path

from config import (
CREATE_NO_WINDOW,
DEFAULT_TIMEOUT,
LONG_TIMEOUT,
get_platform_tools_directory,
)

class ADBManager:
"""Real ADB operations for authorized Android devices."""

def __init__(self, executable=None):
    self.executable = executable or self._find_adb()

def _find_adb(self):
    sdk = get_platform_tools_directory()

    if sdk:
        adb = sdk / "adb.exe"
        if adb.is_file():
            return str(adb)

    return shutil.which("adb")

@property
def available(self):
    return bool(
        self.executable
        and Path(self.executable).is_file()
    )

def run(self, arguments, timeout=DEFAULT_TIMEOUT):
    if not self.available:
        return {
            "success": False,
            "returncode": -1,
            "stdout": "",
            "stderr": "ADB executable not found.",
        }

    try:
        result = subprocess.run(
            [self.executable] + list(arguments),
            capture_output=True,
            text=True,
            errors="replace",
            timeout=timeout,
            creationflags=CREATE_NO_WINDOW,
            shell=False,
        )

        return {
            "success": result.returncode == 0,
            "returncode": result.returncode,
            "stdout": result.stdout,
            "stderr": result.stderr,
        }

    except subprocess.TimeoutExpired:
        return {
            "success": False,
            "returncode": -1,
            "stdout": "",
            "stderr": "ADB command timed out.",
        }

    except OSError as error:
        return {
            "success": False,
            "returncode": -1,
            "stdout": "",
            "stderr": str(error),
        }

def version(self):
    return self.run(["version"])

def devices(self):
    return self.run(["devices", "-l"])

def device_property(self, property_name):
    allowed = {
        "model": "ro.product.model",
        "brand": "ro.product.brand",
        "manufacturer": "ro.product.manufacturer",
        "android": "ro.build.version.release",
        "sdk": "ro.build.version.sdk",
        "security_patch": "ro.build.version.security_patch",
        "build": "ro.build.display.id",
    }

    key = allowed.get(property_name)

    if not key:
        return {
            "success": False,
            "returncode": -1,
            "stdout": "",
            "stderr": "Unsupported property.",
        }

    return self.run(["shell", "getprop", key])

def battery_info(self):
    return self.run(["shell", "dumpsys", "battery"])

def reboot(self, mode="normal"):
    commands = {
        "normal": ["reboot"],
        "recovery": ["reboot", "recovery"],
        "bootloader": ["reboot", "bootloader"],
    }

    if mode not in commands:
        return {
            "success": False,
            "returncode": -1,
            "stdout": "",
            "stderr": "Unsupported reboot mode.",
        }

    return self.run(commands[mode])

def install_apk(self, apk_path):
    path = Path(apk_path)

    if not path.is_file() or path.suffix.lower() != ".apk":
        return {
            "success": False,
            "returncode": -1,
            "stdout": "",
            "stderr": "Select a valid APK file.",
        }

    return self.run(
        ["install", "-r", str(path)],
        timeout=LONG_TIMEOUT,
    )

def uninstall_user_app(self, package_name):
    """Uninstall an app for the current Android user."""

    if not package_name or any(
        char.isspace() for char in package_name
    ):
        return {
            "success": False,
            "returncode": -1,
            "stdout": "",
            "stderr": "Invalid package name.",
        }

    return self.run([
        "shell",
        "pm",
        "uninstall",
        "--user",
        "0",
        package_name,
    ])

def shell_read_only(self, command):
    """Allow only selected read-only diagnostic commands."""

    allowed = {
        "getprop",
        "df -h",
        "wm size",
        "wm density",
        "uptime",
    }

    if command not in allowed:
        return {
            "success": False,
            "returncode": -1,
            "stdout": "",
            "stderr": "Command not allowed.",
        }

    return self.run(["shell"] + command.split())

def logcat(self):
    return self.run(
        ["logcat", "-d", "-t", "500"],
        timeout=LONG_TIMEOUT,
    )

def clear_logcat(self):
    return self.run(["logcat", "-c"])
