import tkinter as tk
from tkinter import filedialog, messagebox
from pathlib import Path
from datetime import datetime
import threading
import queue

import customtkinter as ctk
import config

from modules.adb import ADBManager
from modules.fastboot import FastbootManager
from modules.usb_diagnostics import USBDiagnostics
from modules.mediatek import MediaTekDiagnostics
from modules.firmware import FirmwareManager
from modules.app_manager import AppManager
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

        self.title("NINJA PHOENIX #1")
        self.geometry("1200x800")
        self.minsize(900, 600)
        self.configure(fg_color="#F1F5FA")

        self.events = queue.Queue()
        self.busy = False
        self.closing = False

        self.adb = ADBManager()
        self.fastboot = FastbootManager()
        self.usb = USBDiagnostics()
        self.mtk = MediaTekDiagnostics()
        self.firmware = FirmwareManager()
        self.apps = AppManager(self.adb)
        self.recovery = RecoveryManager(
            self.adb, self.fastboot
        )
        self.logs = LogManager()
        self.backup = BackupManager(self.adb)
        self.scatter = ScatterAnalyzer()
        self.usb_monitor = USBMonitor()

        try:
            icon = config.get_app_icon()
            if icon:
                self.iconbitmap(icon)
        except Exception:
            pass

        self._build_header()
        self._build_tabs()
        self._build_footer()

        self.protocol(
            "WM_DELETE_WINDOW",
            self.close_application
        )

        self.log("NINJA PHOENIX #1 initialized.", "SUCCESS")
        self.log("Ready for device diagnostics.", "INFO")

        self.after(200, self.process_events)
        self.after(1500, self.refresh_status)

    # ------------------------------------------
    # HEADER
    # ------------------------------------------

    def _build_header(self):

        header = ctk.CTkFrame(
            self,
            height=95,
            corner_radius=12,
            fg_color="#102A46"
        )
        header.pack(fill="x", padx=15, pady=(15, 8))
        header.pack_propagate(False)

        ctk.CTkLabel(
            header,
            text="NINJA PHOENIX #1",
            font=("Segoe UI", 27, "bold"),
            text_color="#FFFFFF"
        ).pack(anchor="w", padx=22, pady=(13, 0))

        ctk.CTkLabel(
            header,
            text="ANDROID DIAGNOSTICS & SERVICING SUITE",
            font=("Segoe UI", 11, "bold"),
            text_color="#54C8FF"
        ).pack(anchor="w", padx=24)

    # ------------------------------------------
    # FOOTER
    # ------------------------------------------

    def _build_footer(self):

        footer = ctk.CTkFrame(
            self,
            height=35,
            fg_color="#102A46",
            corner_radius=8
        )
        footer.pack(fill="x", padx=15, pady=(5, 12))

        self.status_label = ctk.CTkLabel(
            footer,
            text="● READY",
            text_color="#58E69B",
            font=("Segoe UI", 11, "bold")
        )
        self.status_label.pack(side="left", padx=12, pady=6)

        ctk.CTkLabel(
            footer,
            text="NINJA PHOENIX #1",
            text_color="#FFFFFF"
        ).pack(side="right", padx=12)

    # ------------------------------------------
    # UI HELPERS
    # ------------------------------------------

    def panel(self, parent, title):

        frame = ctk.CTkFrame(
            parent,
            fg_color="#F4F7FB",
            corner_radius=10
        )
        frame.pack(fill="x", padx=12, pady=8)

        ctk.CTkLabel(
            frame,
            text=title,
            font=("Segoe UI", 14, "bold"),
            text_color="#173654"
        ).pack(anchor="w", padx=12, pady=10)

        return frame

    def action_button(self, parent, label, command):

        button = ctk.CTkButton(
            parent,
            text=label,
            command=command,
            height=35,
            corner_radius=8,
            font=("Segoe UI", 11, "bold")
        )
        button.pack(side="left", padx=5, pady=7)

        return button

    def output_box(self, parent, height=180):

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
        box.configure(state="disabled")

        return box

    def show_output(self, widget, content):

        widget.configure(state="normal")
        widget.delete("1.0", "end")
        widget.insert("end", str(content))
        widget.configure(state="disabled")

    def log(self, message, level="INFO"):

        message = str(message)

        try:
            self.logs.add(level, message)
        except Exception:
            pass

        if not hasattr(self, "console"):
            return

        timestamp = datetime.now().strftime("%H:%M:%S")

        self.console.configure(state="normal")
        self.console.insert(
            "end",
            f"[{timestamp}] [{level}] {message}\n"
        )
        self.console.see("end")
        self.console.configure(state="disabled")

    def display_result(self, widget, result):

        if isinstance(result, dict):
            output = (
                result.get("stdout", "")
                or result.get("output", "")
                or result.get("stderr", "")
                or result.get("error", "")
                or str(result)
            )
            success = result.get("success", False)
        else:
            output = str(result)
            success = True

        self.show_output(widget, output)

        self.log(
            output[:250],
            "SUCCESS" if success else "WARNING"
        )

    # ------------------------------------------
    # BACKGROUND TASKS
    # ------------------------------------------

    def background(self, function, callback):

        if self.busy:
            self.log("Another operation is running.", "WARNING")
            return

        self.busy = True
        self.status_label.configure(text="● WORKING...")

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

        if self.closing:
            return

        try:
            while True:

                item = self.events.get_nowait()

                if item[0] == "result":
                    try:
                        item[1](item[2])
                    except Exception as error:
                        self.log(str(error), "ERROR")

                elif item[0] == "error":
                    self.log(item[1], "ERROR")

                elif item[0] == "finished":
                    self.busy = False
                    self.status_label.configure(text="● READY")

                elif item[0] == "usb_event":
                    self.log(item[1], "INFO")

        except queue.Empty:
            pass

        self.after(200, self.process_events)

    # ------------------------------------------
    # TAB CREATION
    # ------------------------------------------

    def _build_tabs(self):

        self.tabs = ctk.CTkTabview(
            self,
            corner_radius=12,
            fg_color="#FFFFFF"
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
        self._mediatek_tab()
        self._spd_tab()
        self._firmware_tab()
        self._security_tab()
        self._logs_tab()

    # ------------------------------------------
    # DASHBOARD
    # ------------------------------------------

    def _dashboard_tab(self):

        tab = self.tabs.tab("Dashboard")

        cards = ctk.CTkFrame(tab, fg_color="transparent")
        cards.pack(fill="x", padx=10, pady=15)

        self.dashboard_values = {}

        for title, key in [
            ("ADB", "adb"),
            ("FASTBOOT", "fastboot"),
            ("COM PORTS", "com"),
            ("PLATFORM TOOLS", "sdk")
        ]:

            card = ctk.CTkFrame(
                cards,
                fg_color="#EAF2FC",
                corner_radius=10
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
                font=("Segoe UI", 10, "bold"),
                text_color="#49627C"
            ).pack(pady=(12, 3))

            value = ctk.CTkLabel(
                card,
                text="Checking...",
                font=("Segoe UI", 14, "bold"),
                text_color="#087FE5"
            )
            value.pack(pady=(0, 12))

            self.dashboard_values[key] = value

        panel = self.panel(tab, "DEVICE DIAGNOSTICS")

        self.action_button(panel, "Scan ADB", self.scan_adb)
        self.action_button(panel, "Scan Fastboot", self.scan_fastboot)
        self.action_button(panel, "Scan USB", self.scan_usb)
        self.action_button(panel, "Scan MediaTek", self.scan_mtk)

        panel = self.panel(tab, "USB MONITOR")

        self.action_button(
            panel, "Start Monitoring", self.start_usb_monitor
        )
        self.action_button(
            panel, "Stop Monitoring", self.stop_usb_monitor
        )

        self.dashboard_output = self.output_box(tab, 170)

    # ------------------------------------------
    # ADB / FASTBOOT TAB
    # ------------------------------------------

    def _adb_tab(self):

        tab = self.tabs.tab("ADB & Fastboot")

        panel = self.panel(tab, "ADB OPERATIONS")

        actions = [
            ("Check Devices", self.scan_adb),
            ("Device Information", self.device_information),
            ("Battery Information", self.battery_information),
            ("Reboot Normal", lambda: self.adb_reboot("normal")),
            ("Recovery", lambda: self.adb_reboot("recovery")),
            ("Bootloader", lambda: self.adb_reboot("bootloader")),
            ("Install APK", self.install_apk)
        ]

        for label, command in actions:
            self.action_button(panel, label, command)

        panel = self.panel(tab, "FASTBOOT OPERATIONS")

        actions = [
            ("Check Fastboot", self.scan_fastboot),
            ("Fastboot Information", self.fastboot_information),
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
                self.adb_output, result
            )
        )

    def device_information(self):

        def task():

            properties = [
                "model",
                "brand",
                "manufacturer",
                "android",
                "security_patch"
            ]

            return {
                key: self.adb.device_property(key)
                for key in properties
            }

        def done(result):

            lines = []

            for key, value in result.items():

                if isinstance(value, dict):
                    content = (
                        value.get("stdout", "").strip()
                        or value.get("stderr", "").strip()
                        or "Unavailable"
                    )
                else:
                    content = str(value)

                lines.append(f"{key}: {content}")

            self.show_output(
                self.adb_output,
                "\n".join(lines)
            )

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
            f"Reboot connected device into {mode}?"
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
                self.adb_output, result
            )
        )

    def fastboot_information(self):

        self.background(
            self.fastboot.device_info,
            lambda result: self.show_output(
                self.adb_output, str(result)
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
        
    # ------------------------------------------
    # USB DIAGNOSTICS
    # ------------------------------------------

    def scan_usb(self):

        self.background(
            self.usb.scan_windows_usb,
            lambda result: self.show_output(
                self.dashboard_output, str(result)
            )
        )

    def start_usb_monitor(self):

        def callback(event):
            self.events.put(("usb_event", str(event)))

        try:
            self.usb_monitor.start(callback)
            self.log("USB monitoring started.", "SUCCESS")
        except Exception as error:
            self.log(str(error), "ERROR")

    def stop_usb_monitor(self):

        try:
            self.usb_monitor.stop()
            self.log("USB monitoring stopped.", "INFO")
        except Exception as error:
            self.log(str(error), "ERROR")

    # ------------------------------------------
    # MEDIATEK
    # ------------------------------------------

    def _mediatek_tab(self):

        tab = self.tabs.tab("MediaTek")

        panel = self.panel(tab, "MEDIATEK DIAGNOSTICS")

        self.action_button(
            panel, "Scan MediaTek", self.scan_mtk
        )
        self.action_button(
            panel, "Device Report", self.mtk_report
        )

        ctk.CTkLabel(
            tab,
            text=(
                "Detection does not confirm BROM or Preloader access. "
                "Compatible drivers and authorized tools are required."
            ),
            text_color="#A35B00",
            wraplength=900
        ).pack(pady=8)

        self.mtk_output = self.output_box(tab, 260)

    def scan_mtk(self):

        self.background(
            self.mtk.get_mediatek_devices,
            lambda result: self.show_output(
                self.mtk_output, str(result)
            )
        )

    def mtk_report(self):

        self.background(
            self.mtk.get_device_report,
            lambda result: self.show_output(
                self.mtk_output, str(result)
            )
        )

    # ------------------------------------------
    # SPD / UNISOC
    # ------------------------------------------

    def _spd_tab(self):

        tab = self.tabs.tab("SPD Diagnostics")

        panel = self.panel(
            tab, "SPREADTRUM / UNISOC DIAGNOSTICS"
        )

        self.action_button(
            panel, "Scan Serial Ports", self.spd_scan
        )
        self.action_button(
            panel, "USB Problem Check", self.scan_usb
        )

        self.spd_output = self.output_box(tab, 270)

    def spd_scan(self):

        def task():

            ports = self.usb.scan_com_ports()

            return {
                "ports": ports,
                "note": (
                    "COM detection does not confirm "
                    "Spreadtrum download mode."
                )
            }

        self.background(
            task,
            lambda result: self.show_output(
                self.spd_output, str(result)
            )
        )

    # ------------------------------------------
    # FIRMWARE AND BACKUP
    # ------------------------------------------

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
            filetypes=[("Scatter files", "*.txt")]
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

    # ------------------------------------------
    # APPS AND SECURITY
    # ------------------------------------------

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

        self.security_output = self.output_box(tab, 250)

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

        if not keyword:
            return

        self.background(
            lambda: self.apps.search_package(keyword),
            lambda result: self.display_result(
                self.security_output, result
            )
        )

    def security_report(self):

        def task():

            adb_result = self.adb.devices()
            fastboot_result = self.fastboot.devices()

            return (
                "SECURITY DIAGNOSTIC REPORT\n"
                "==========================\n\n"
                f"ADB STATUS:\n{adb_result}\n\n"
                f"FASTBOOT STATUS:\n{fastboot_result}\n\n"
                "This report does not extract passwords, "
                "PINs or patterns, or bypass device security."
            )

        self.background(
            task,
            lambda result: self.show_output(
                self.security_output, result
            )
        )

    def recovery_check(self):

        self.background(
            self.recovery.recovery_checklist,
            lambda result: self.show_output(
                self.security_output, str(result)
            )
        )

    # ------------------------------------------
    # LOGS AND SDK
    # ------------------------------------------

    def _logs_tab(self):

        tab = self.tabs.tab("Logs & SDK")

        panel = self.panel(tab, "PLATFORM TOOLS")

        self.action_button(
            panel, "Verify SDK", self.verify_sdk
        )
        self.action_button(
            panel, "Check Drivers", self.scan_usb
        )

        panel = self.panel(tab, "APPLICATION LOGS")

        self.action_button(
            panel, "Save Logs", self.save_logs
        )
        self.action_button(
            panel, "Clear Logs", self.clear_logs
        )

        self.console = self.output_box(tab, 300)

    def verify_sdk(self):

        try:

            folder = Path(
                config.get_platform_tools_directory()
            )

            adb_file = folder / "adb.exe"
            fastboot_file = folder / "fastboot.exe"

            report = (
                "PLATFORM TOOLS CHECK\n"
                "====================\n\n"
                f"Directory: {folder}\n\n"
                f"ADB: {'AVAILABLE' if adb_file.exists() else 'MISSING'}\n"
                f"FASTBOOT: {'AVAILABLE' if fastboot_file.exists() else 'MISSING'}"
            )

            self.show_output(self.console, report)
            self.log("SDK verification completed.", "SUCCESS")

        except Exception as error:
            self.log(f"SDK check failed: {error}", "ERROR")

    def save_logs(self):

        path = filedialog.asksaveasfilename(
            defaultextension=".txt",
            initialfile="NINJA-PHOENIX-Logs.txt",
            filetypes=[("Text files", "*.txt")]
        )

        if not path:
            return

        try:

            content = self.console.get("1.0", "end")

            Path(path).write_text(
                content,
                encoding="utf-8"
            )

            self.log("Logs saved successfully.", "SUCCESS")

        except Exception as error:

            messagebox.showerror(
                "Save Error", str(error)
            )

    def clear_logs(self):

        self.console.configure(state="normal")
        self.console.delete("1.0", "end")
        self.console.configure(state="disabled")

        self.logs.clear()

    # ------------------------------------------
    # DASHBOARD STATUS
    # ------------------------------------------

    def refresh_status(self):

        if self.closing:
            return

        try:

            folder = Path(
                config.get_platform_tools_directory()
            )

            available = (
                (folder / "adb.exe").exists()
                and (folder / "fastboot.exe").exists()
            )

            self.dashboard_values["sdk"].configure(
                text="Available" if available else "Missing"
            )

        except Exception:

            self.dashboard_values["sdk"].configure(
                text="Unknown"
            )

        try:

            ports = self.usb.scan_com_ports()

            self.dashboard_values["com"].configure(
                text=str(len(ports))
            )

        except Exception:

            self.dashboard_values["com"].configure(
                text="Unknown"
            )

        self.after(10000, self.refresh_status)

    # ------------------------------------------
    # APPLICATION EXIT
    # ------------------------------------------

    def close_application(self):

        if not messagebox.askyesno(
            "Exit",
            "Close NINJA PHOENIX #1?"
        ):
            return

        self.closing = True

        try:
            self.usb_monitor.stop()
        except Exception:
            pass

        self.destroy()


# ==============================================
# MAIN ENTRY POINT
# ==============================================

if __name__ == "__main__":

    application = NinjaPhoenix()
    application.mainloop()
    
