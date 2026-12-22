
import customtkinter as ctk
import tkinter as tk
from tkinter import filedialog, messagebox
import threading
import queue
import subprocess
import platform
from datetime import datetime
from pathlib import Path

import config

from modules.adb import ADBManager
from modules.fastboot import FastbootManager
from modules.usb_diagnostics import USBDiagnostics
from modules.mediatek import MediaTekDiagnostics
from modules.firmware import FirmwareManager
from modules.app_manager import AppManager
from modules.security import SecurityDiagnostics
from modules.recovery import RecoveryManager
from modules.logs import LogManager
from modules.backup import BackupManager
from modules.scatter import ScatterAnalyzer
from modules.usb_monitor import USBMonitor


ctk.set_appearance_mode("light")
ctk.set_default_color_theme("blue")


class NinjaPhoenix(ctk.CTk):

    def __init__(self):
        super().__init__()

        self.title(f"{config.APP_NAME} | Ultimate Servicing Suite")
        self.geometry(
            f"{config.WINDOW_WIDTH}x{config.WINDOW_HEIGHT}"
        )
        self.minsize(config.MIN_WIDTH, config.MIN_HEIGHT)
        self.configure(fg_color="#F1F5FA")

        icon = config.get_app_icon()
        if icon:
            try:
                self.iconbitmap(icon)
            except tk.TclError:
                pass

        self.adb = ADBManager()
        self.fastboot = FastbootManager()
        self.usb = USBDiagnostics()
        self.mtk = MediaTekDiagnostics()
        self.firmware = FirmwareManager()
        self.apps = AppManager(self.adb)
        self.security = SecurityDiagnostics(
            self.adb, self.fastboot
        )
        self.recovery = RecoveryManager(
            self.adb, self.fastboot
        )
        self.logs = LogManager()
        self.backup = BackupManager(self.adb)
        self.scatter = ScatterAnalyzer()
        self.usb_monitor = USBMonitor()

        self.events = queue.Queue()
        self.busy = False

        self._build_header()
        self._build_tabs()
        self._build_status()

        self.protocol("WM_DELETE_WINDOW", self.close_application)

        self.log("NINJA PHOENIX #1 initialized.", "SUCCESS")
        self.log("Ready for device diagnostics.", "INFO")

        self.after(200, self.process_events)
        self.after(1500, self.refresh_status)

    # ---------------- HEADER ----------------

    def _build_header(self):
        header = ctk.CTkFrame(
            self,
            height=100,
            corner_radius=14,
            fg_color="#102A46"
        )
        header.pack(fill="x", padx=15, pady=(15, 8))
        header.pack_propagate(False)

        ctk.CTkLabel(
            header,
            text="NINJA PHOENIX #1",
            font=("Segoe UI", 27, "bold"),
            text_color="#FFFFFF"
        ).pack(anchor="w", padx=22, pady=(15, 0))

        ctk.CTkLabel(
            header,
            text="ULTIMATE ANDROID DIAGNOSTICS & SERVICING SUITE",
            font=("Segoe UI", 11, "bold"),
            text_color="#54C8FF"
        ).pack(anchor="w", padx=24)

    # ---------------- TABS ----------------

    def _build_tabs(self):
        self.tabs = ctk.CTkTabview(
            self,
            corner_radius=12,
            fg_color="#FFFFFF",
            segmented_button_fg_color="#DCE8F5",
            segmented_button_selected_color="#087FE5",
            segmented_button_selected_hover_color="#0568BE",
            segmented_button_unselected_color="#DCE8F5",
            text_color="#102A46"
        )
        self.tabs.pack(
            fill="both",
            expand=True,
            padx=15,
            pady=5
        )

        names = [
            "Dashboard",
            "ADB & Fastboot",
            "MediaTek",
            "SPD Diagnostics",
            "Firmware & Backup",
            "Apps & Security",
            "Logs & SDK"
        ]

        for name in names:
            self.tabs.add(name)

        self._dashboard_tab()
        self._adb_tab()
        self._mtk_tab()
        self._spd_tab()
        self._firmware_tab()
        self._security_tab()
        self._logs_tab()

    # ---------------- HELPERS ----------------

    def panel(self, parent, title):
        frame = ctk.CTkFrame(
            parent,
            fg_color="#F4F7FB",
            corner_radius=12
        )
        frame.pack(fill="x", padx=12, pady=8)

        ctk.CTkLabel(
            frame,
            text=title,
            font=("Segoe UI", 15, "bold"),
            text_color="#173654"
        ).pack(anchor="w", padx=12, pady=10)

        return frame

    def action_button(self, parent, text, command):
        button = ctk.CTkButton(
            parent,
            text=text,
            command=command,
            height=35,
            corner_radius=8,
            font=("Segoe UI", 11, "bold")
        )
        button.pack(side="left", padx=5, pady=7)
        return button

    def output_box(self, parent, height=160):
        box = ctk.CTkTextbox(
            parent,
            height=height,
            fg_color="#071426",
            text_color="#B9E6FF",
            font=("Consolas", 11),
            corner_radius=8,
            wrap="word"
        )
        box.pack(fill="both", expand=True, padx=12, pady=8)
        return box

    def show_output(self, widget, text):
        widget.configure(state="normal")
        widget.delete("1.0", "end")
        widget.insert("end", str(text))
        widget.configure(state="disabled")

    def log(self, message, level="INFO"):
        self.logs.add(level, message)
        timestamp = datetime.now().strftime("%H:%M:%S")

        self.console.configure(state="normal")
        self.console.insert(
            "end",
            f"[{timestamp}] [{level}] {message}\n"
        )
        self.console.see("end")
        self.console.configure(state="disabled")

    def background(self, function, callback):
        if self.busy:
            self.log("Another operation is running.", "WARNING")
            return

        self.busy = True
        self.status_label.configure(text="● Working...")

        def worker():
            try:
                result = function()
                self.events.put(("result", callback, result))
            except Exception as error:
                self.events.put(("error", str(error)))
            finally:
                self.events.put(("finished", None, None))

        threading.Thread(
            target=worker,
            daemon=True
        ).start()

    def process_events(self):
        try:
            while True:
                item = self.events.get_nowait()

                if item[0] == "result":
                    _, callback, result = item
                    callback(result)

                elif item[0] == "error":
                    self.log(item[1], "ERROR")

                elif item[0] == "finished":
                    self.busy = False
                    self.status_label.configure(text="● Ready")

        except queue.Empty:
            pass

        self.after(200, self.process_events)

    # ---------------- DASHBOARD ----------------

    def _dashboard_tab(self):
        tab = self.tabs.tab("Dashboard")

        cards = ctk.CTkFrame(tab, fg_color="transparent")
        cards.pack(fill="x", padx=10, pady=15)

        self.dashboard_values = {}

        items = [
            ("ADB", "adb"),
            ("FASTBOOT", "fastboot"),
            ("COM PORTS", "com"),
            ("PLATFORM TOOLS", "sdk")
        ]

        for title, key in items:
            card = ctk.CTkFrame(
                cards,
                fg_color="#EAF2FC",
                corner_radius=12
            )
            card.pack(
                side="left",
                expand=True,
                fill="x",
                padx=5
            )

            ctk.CTkLabel(
                card,
                text=title,
                font=("Segoe UI", 11, "bold"),
                text_color="#49627C"
            ).pack(pady=(12, 3))

            value = ctk.CTkLabel(
                card,
                text="Checking...",
                font=("Segoe UI", 15, "bold"),
                text_color="#087FE5"
            )
            value.pack(pady=(0, 12))

            self.dashboard_values[key] = value

        panel = self.panel(tab, "DEVICE DIAGNOSTICS")

        self.action_button(
            panel, "Scan ADB", self.scan_adb
        )
        self.action_button(
            panel, "Scan Fastboot", self.scan_fastboot
        )
        self.action_button(
            panel, "Scan USB", self.scan_usb
        )
        self.action_button(
            panel, "Scan MediaTek", self.scan_mtk
        )

        panel = self.panel(tab, "USB MONITOR")

        self.action_button(
            panel, "Start Monitoring",
            self.start_usb_monitor
        )
        self.action_button(
            panel, "Stop Monitoring",
            self.stop_usb_monitor
        )

        self.dashboard_output = self.output_box(tab, 170)

    # ---------------- ADB / FASTBOOT ----------------

    def _adb_tab(self):
        tab = self.tabs.tab("ADB & Fastboot")

        panel = self.panel(tab, "ADB DEVICE OPERATIONS")

        actions = [
            ("Check Devices", self.scan_adb),
            ("Device Information", self.device_information),
            ("Battery Information", self.battery_information),
            ("Reboot Normal", lambda: self.adb_reboot("normal")),
            ("Recovery", lambda: self.adb_reboot("recovery")),
            ("Bootloader", lambda: self.adb_reboot("bootloader")),
            ("Install APK", self.install_apk),
        ]

        for label, command in actions:
            self.action_button(panel, label, command)

        panel = self.panel(tab, "FASTBOOT OPERATIONS")

        actions = [
            ("Check Fastboot", self.scan_fastboot),
            ("Fastboot Info", self.fastboot_information),
            ("Reboot System", self.fastboot_reboot),
            ("Reboot Bootloader", self.fastboot_bootloader)
        ]

        for label, command in actions:
            self.action_button(panel, label, command)

        self.adb_output = self.output_box(tab, 250)

    def scan_adb(self):
        self.background(
            self.adb.devices,
            lambda result: self.display_result(
                self.adb_output if hasattr(self, "adb_output")
                else self.dashboard_output,
                result
            )
        )

    def display_result(self, widget, result):
        output = (
            result.get("stdout", "")
            or result.get("output", "")
            or result.get("stderr", "")
            or result.get("error", "")
            or "No output."
        )
        self.show_output(widget, output)
        self.log(output[:200], "SUCCESS" if result.get("success") else "WARNING")

    def device_information(self):
        def task():
            properties = [
                "model", "brand", "manufacturer",
                "android", "security_patch"
            ]
            return {
                key: self.adb.device_property(key)
                for key in properties
            }

        def done(result):
            lines = []
            for key, value in result.items():
                lines.append(
                    f"{key}: {value.get('stdout', '').strip() or value.get('stderr', 'Unavailable')}"
                )
            self.show_output(self.adb_output, "\n".join(lines))

        self.background(task, done)

    def battery_information(self):
        self.background(
            self.adb.battery_info,
            lambda result: self.display_result(
                self.adb_output, result
            )
        )

    def adb_reboot(self, mode):
        if not messagebox.askyesno(
            "Confirm Reboot",
            f"Reboot connected Android device into {mode}?"
        ):
            return

        self.background(
            lambda: self.adb.reboot(mode),
            lambda result: self.display_result(
                self.adb_output, result
            )
        )

    def install_apk(self):
        path = filedialog.askopenfilename(
            filetypes=[("Android APK", "*.apk")]
        )
        if not path:
            return

        self.background(
            lambda: self.adb.install_apk(path),
            lambda result: self.display_result(
                self.adb_output, result
            )
        )

    def scan_fastboot(self):
        self.background(
            self.fastboot.devices,
            lambda result: self.display_result(
                self.adb_output if hasattr(self, "adb_output")
                else self.dashboard_output,
                result
            )
        )

    def fastboot_information(self):
        self.background(
            self.fastboot.device_info,
            lambda result: self.show_output(
                self.adb_output,
                str(result)
            )
        )

    def fastboot_reboot(self):
        self.background(
            self.fastboot.reboot_system,
            lambda result: self.display_result(
                self.adb_output, result
            )
        )

    def fastboot_bootloader(self):
        self.background(
            self.fastboot.reboot_bootloader,
            lambda result: self.display_result(
                self.adb_output, result
            )
        )

    # ---------------- MEDIATEK ----------------

    def _mtk_tab(self):
        tab = self.tabs.tab("MediaTek")

        panel = self.panel(tab, "MEDIATEK DIAGNOSTICS")

        self.action_button(
            panel, "Scan COM Ports", self.scan_mtk
        )
        self.action_button(
            panel, "MTK Device Report", self.mtk_report
        )

        ctk.CTkLabel(
            tab,
            text="Detection only: BROM/Preloader access requires compatible authorized local tools and drivers.",
            text_color="#A35B00",
            wraplength=900
        ).pack(pady=8)

        self.mtk_output = self.output_box(tab, 260)

    def scan_mtk(self):
        self.background(
            self.mtk.get_mediatek_devices,
            lambda result: self.show_output(
                self.mtk_output if hasattr(self, "mtk_output")
                else self.dashboard_output,
                str(result)
            )
        )

    def mtk_report(self):
        self.background(
            self.mtk.get_device_report,
            lambda result: self.show_output(
                self.mtk_output, result
            )
        )

    # ---------------- SPD ----------------

    def _spd_tab(self):
        tab = self.tabs.tab("SPD Diagnostics")

        panel = self.panel(tab, "SPREADTRUM / UNISOC")

        self.action_button(
            panel, "Scan Serial Ports", self.spd_scan
        )
        self.action_button(
            panel, "USB Problem Check", self.scan_usb
        )

        self.spd_output = self.output_box(tab, 270)

    def spd_scan(self):
        def task():
            devices = self.usb.scan_com_ports()
            return {
                "devices": devices,
                "note": (
                    "COM port detection does not confirm "
                    "Spreadtrum download mode."
                )
            }

        self.background(
            task,
            lambda result: self.show_output(
                self.spd_output, str(result)
            )
        )

    # ---------------- FIRMWARE / BACKUP ----------------

    def _firmware_tab(self):
        tab = self.tabs.tab("Firmware & Backup")

        panel = self.panel(tab, "FIRMWARE INSPECTION")

        self.action_button(
            panel, "Inspect Firmware", self.inspect_firmware
        )
        self.action_button(
            panel, "Analyze Scatter", self.analyze_scatter
        )
        self.action_button(
            panel, "Export Device Report", self.export_backup
        )
        self.action_button(
            panel, "Export Android Logs", self.export_android_logs
        )

        self.firmware_output = self.output_box(tab, 270)

    def inspect_firmware(self):
        path = filedialog.askopenfilename(
            filetypes=[
                ("Firmware files", "*.zip *.bin *.img *.mbn *.pac *.txt"),
                ("All files", "*.*")
            ]
        )
        if not path:
            return

        self.background(
            lambda: self.firmware.inspect_file(path),
            lambda result: self.show_output(
                self.firmware_output, str(result)
            )
        )

    def analyze_scatter(self):
        path = filedialog.askopenfilename(
            filetypes=[("Scatter TXT", "*.txt")]
        )
        if not path:
            return

        self.background(
            lambda: self.scatter.analyze(path),
            lambda result: self.show_output(
                self.firmware_output, str(result)
            )
        )

    def export_backup(self):
        folder = filedialog.askdirectory()
        if not folder:
            return

        self.background(
            lambda: self.backup.export_device_information(folder),
            lambda result: self.display_result(
                self.firmware_output, result
            )
        )

    def export_android_logs(self):
        folder = filedialog.askdirectory()
        if not folder:
            return

        self.background(
            lambda: self.backup.export_logcat(folder),
            lambda result: self.display_result(
                self.firmware_output, result
            )
        )

    # ---------------- SECURITY ----------------

    def _security_tab(self):
        tab = self.tabs.tab("Apps & Security")

        panel = self.panel(tab, "APPLICATION MANAGER")

        self.action_button(
            panel, "List Installed Apps", self.list_apps
        )
        self.action_button(
            panel, "List Third-Party Apps", self.list_third_party
        )
        self.action_button(
            panel, "Search Package", self.search_apps
        )

        panel = self.panel(tab, "SECURITY DIAGNOSTICS")

        self.action_button(
            panel, "Security Report", self.security_report
        )
        self.action_button(
            panel, "Recovery Checklist", self.recovery_check
        )

        self.security_output = self.output_box(tab, 240)

    def list_apps(self):
        self.background(
            self.apps.list_installed_apps,
            lambda result: self.display_result(
                self.security_output, result
            )
        )

    def list_third_party(self):
        self.background(
            lambda: self.apps.list_installed_apps(True),
            lambda result: self.display_result(
                self.security_output, result
            )
        )

    def search_apps(self):
        dialog = ctk.CTkInputDialog(
            text="Enter package keyword:",
            title="Package Search"
        )
        keyword = dialog.get_input()

        if keyword:
            self.background(
                lambda: self.apps.search_package(keyword),
                lambda result: self.display_result(
                    self.security_output, result
                )
            )

    def security_report(self):
        self.background(
            self.security.create_report,
            lambda result: self.show_output(
                self.security_output, str(result)
            )
        )

    def recovery_check(self):
        self.show_output(
            self.security_output,
            str(self.recovery.recovery_checklist())
        )

    # ---------------- LOGS ----------------

    def _logs_tab(self):
        tab = self.tabs.tab("Logs & SDK")

        panel = self.panel(tab, "PLATFORM TOOLS STATUS")

        self.action_button(
            panel, "Verify SDK", self.verify_sdk
        )
        self.action_button(
            panel, "Check Drivers", self.scan_usb
        )
                self.action_button(
            panel, "Verify SDK", self.verify_sdk
        )
        self.action_button(
            panel, "Check Drivers", self.scan_usb
        )
  
