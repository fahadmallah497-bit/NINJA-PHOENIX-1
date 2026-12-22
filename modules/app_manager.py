import re
from config import LONG_TIMEOUT


class AppManager:
    """Authorized Android application management using ADB."""

    PACKAGE_PATTERN = re.compile(
        r"^[A-Za-z0-9_]+(?:\.[A-Za-z0-9_]+)+$"
    )

    def __init__(self, adb_manager):
        self.adb = adb_manager

    def _valid_package(self, package_name):
        return bool(
            package_name
            and self.PACKAGE_PATTERN.fullmatch(package_name)
        )

    def list_installed_apps(self, third_party=False):
        args = ["shell", "pm", "list", "packages"]

        if third_party:
            args.append("-3")

        return self.adb.run(
            args,
            timeout=LONG_TIMEOUT
        )

    def search_package(self, keyword):
        if not keyword or len(keyword) > 100:
            return {
                "success": False,
                "stderr": "Invalid search keyword."
            }

        result = self.list_installed_apps()

        if not result["success"]:
            return result

        matches = [
            line.strip()
            for line in result["stdout"].splitlines()
            if keyword.lower() in line.lower()
        ]

        return {
            "success": True,
            "stdout": "\n".join(matches),
            "stderr": ""
        }

    def get_app_path(self, package_name):
        if not self._valid_package(package_name):
            return {
                "success": False,
                "stderr": "Invalid package name."
            }

        return self.adb.run([
            "shell",
            "pm",
            "path",
            package_name
        ])

    def get_app_permissions(self, package_name):
        if not self._valid_package(package_name):
            return {
                "success": False,
                "stderr": "Invalid package name."
            }

        return self.adb.run([
            "shell",
            "dumpsys",
            "package",
            package_name
        ])

    def uninstall_user_app(self, package_name):
        """Uninstall selected app for Android user 0."""

        if not self._valid_package(package_name):
            return {
                "success": False,
                "stderr": "Invalid package name."
            }

        return self.adb.run([
            "shell",
            "pm",
            "uninstall",
            "--user",
            "0",
            package_name
        ])

    def disable_user_app(self, package_name):
        if not self._valid_package(package_name):
            return {
                "success": False,
                "stderr": "Invalid package name."
            }

        return self.adb.run([
            "shell",
            "pm",
            "disable-user",
            "--user",
            "0",
            package_name
        ])

    def enable_user_app(self, package_name):
        if not self._valid_package(package_name):
            return {
                "success": False,
                "stderr": "Invalid package name."
            }

        return self.adb.run([
            "shell",
            "pm",
            "enable",
            package_name
        ])

    def clear_app_data(self, package_name):
        if not self._valid_package(package_name):
            return {
                "success": False,
                "stderr": "Invalid package name."
            }

        return self.adb.run([
            "shell",
            "pm",
            "clear",
            package_name
        ])

    def install_apk(self, apk_path):
        return self.adb.install_apk(apk_path)

    def plugin_status(self):
        """Inspect installed third-party packages."""

        return self.list_installed_apps(third_party=True)
