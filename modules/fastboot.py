import subprocess
import shutil
from pathlib import Path

from config import (
    CREATE_NO_WINDOW,
    DEFAULT_TIMEOUT,
    LONG_TIMEOUT,
    get_platform_tools_directory,
)


class FastbootManager:
    def __init__(self):
        self.executable = self._find_fastboot()

    def _find_fastboot(self):
        platform_tools = get_platform_tools_directory()

        if platform_tools:
            exe = Path(platform_tools) / "fastboot.exe"
            if exe.is_file():
                return str(exe)

        return shutil.which("fastboot")

    @property
    def available(self):
        return bool(
            self.executable
            and Path(self.executable).is_file()
        )

    def run(self, args, timeout=DEFAULT_TIMEOUT):
        if not self.available:
            return {
                "success": False,
                "output": "fastboot.exe not found. Install Google Platform-Tools."
            }

        command = [self.executable] + list(args)

        try:
            result = subprocess.run(
                command,
                capture_output=True,
                text=True,
                timeout=timeout,
                creationflags=CREATE_NO_WINDOW,
                errors="replace"
            )

            output = (
                result.stdout.strip()
                + "\n"
                + result.stderr.strip()
            ).strip()

            return {
                "success": result.returncode == 0,
                "output": output or "Command completed with no output.",
                "returncode": result.returncode
            }

        except subprocess.TimeoutExpired:
            return {
                "success": False,
                "output": "Fastboot command timed out."
            }

        except Exception as error:
            return {
                "success": False,
                "output": str(error)
            }

    def version(self):
        return self.run(["--version"])

    def devices(self):
        return self.run(["devices", "-l"])

    def get_variable(self, variable):
        if not variable or not variable.replace("_", "").isalnum():
            return {
                "success": False,
                "output": "Invalid variable name."
            }

        return self.run(["getvar", variable])

    def device_info(self):
        variables = [
            "product",
            "serialno",
            "secure",
            "unlocked",
            "is-userspace",
            "current-slot"
        ]

        information = {}

        for variable in variables:
            result = self.get_variable(variable)
            information[variable] = result["output"]

        return information

    def reboot_system(self):
        return self.run(["reboot"])

    def reboot_bootloader(self):
        return self.run(["reboot-bootloader"])

    def reboot_recovery(self):
        return self.run(["reboot", "recovery"])

    def reboot_fastbootd(self):
        return self.run(["reboot", "fastboot"])

    def continue_boot(self):
        return self.run(["continue"])

    def check_connection(self):
        result = self.devices()

        if not result["success"]:
            return False

        output = result["output"].lower()

        return (
            bool(output)
            and "no permissions" not in output
            and "waiting for" not in output
            and "fastboot" in output
        )
