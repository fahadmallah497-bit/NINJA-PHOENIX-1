from pathlib import Path
import sys

APP_NAME = "NINJA PHOENIX #1"
APP_VERSION = "2.0.0"
APP_SUBTITLE = "ULTIMATE ANDROID RECOVERY & SERVICING SUITE"
DEVELOPER = "TEAM NINJA"

WINDOW_WIDTH = 1250
WINDOW_HEIGHT = 800
MIN_WIDTH = 1000
MIN_HEIGHT = 650

COLORS = {
"background": "#08111F",
"sidebar": "#0D1B2D",
"panel": "#12263D",
"panel_hover": "#193653",
"primary": "#168BFF",
"secondary": "#35C5FF",
"text": "#F2F7FF",
"muted": "#9BAFC5",
"success": "#20C997",
"warning": "#FFB020",
"danger": "#FF5263",
"border": "#25415F",
"console": "#050C16",
}

SUPPORTED_SYSTEMS = ["Windows 10", "Windows 11"]

DEFAULT_TIMEOUT = 30
LONG_TIMEOUT = 300

CREATE_NO_WINDOW = getattr(
import("subprocess"),
"CREATE_NO_WINDOW",
0
)

def resource_path(*parts):
"""Find bundled resources in development and EXE mode."""

if getattr(sys, "frozen", False):
    base = Path(sys._MEIPASS)
else:
    base = Path(__file__).resolve().parent

return base.joinpath(*parts)

def application_directory():
"""Return the actual application directory."""

if getattr(sys, "frozen", False):
    return Path(sys.executable).resolve().parent

return Path(__file__).resolve().parent

def get_platform_tools_directory():
"""Find bundled Google Platform-Tools."""

candidates = [
    application_directory() / "platform-tools",
    resource_path("platform-tools"),
]

for directory in candidates:
    if (directory / "adb.exe").is_file():
        return directory

return None

def get_app_icon():
"""Return icon path if available."""

icon = resource_path("assets", "app_icon.ico")

if icon.is_file():
    return str(icon)

return None

MODULES = [
"Dashboard",
"ADB Manager",
"Fastboot Manager",
"MediaTek BROM",
"Preloader Detector",
"Unknown USB Diagnostics",
"FRP Diagnostics",
"MDM Diagnostics",
"App Manager",
"Plugin Manager",
"Firmware Center",
"Scatter Analyzer",
"Flash Center",
"Passcode Security",
"Pattern Security",
"Battery Center",
"System Information",
"USB Monitor",
"COM Port Manager",
"SPD Diagnostics",
"Log Center",
"APK Installer",
"Recovery Center",
"Backup Center",
"Ninja Terminal",
]
