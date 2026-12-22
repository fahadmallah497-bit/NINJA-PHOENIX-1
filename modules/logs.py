import json
import threading
import traceback
from datetime import datetime
from pathlib import Path


class LogManager:
    def __init__(self, log_directory="logs"):
        self.log_directory = Path(log_directory)
        self.log_directory.mkdir(parents=True, exist_ok=True)

        self._logs = []
        self._lock = threading.Lock()

    def _create_entry(self, level, message, details=None):
        return {
            "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "level": str(level).upper(),
            "message": str(message),
            "details": str(details) if details else ""
        }

    def add(self, level, message, details=None):
        entry = self._create_entry(level, message, details)

        with self._lock:
            self._logs.append(entry)

        return entry

    def info(self, message):
        return self.add("INFO", message)

    def warning(self, message):
        return self.add("WARNING", message)

    def error(self, message, details=None):
        return self.add("ERROR", message, details)

    def exception(self, message):
        details = traceback.format_exc()
        return self.error(message, details)

    def success(self, message):
        return self.add("SUCCESS", message)

    def get_logs(self, level=None):
        with self._lock:
            logs = list(self._logs)

        if level:
            logs = [
                entry for entry in logs
                if entry["level"] == str(level).upper()
            ]

        return logs

    def clear(self):
        with self._lock:
            self._logs.clear()

    def export_txt(self, filename=None):
        if filename is None:
            filename = (
                "ninja_logs_"
                + datetime.now().strftime("%Y%m%d_%H%M%S")
                + ".txt"
            )

        path = self.log_directory / filename
        logs = self.get_logs()

        with path.open("w", encoding="utf-8") as file:
            for entry in logs:
                file.write(
                    f"[{entry['timestamp']}] "
                    f"[{entry['level']}] "
                    f"{entry['message']}\n"
                )

                if entry["details"]:
                    file.write(entry["details"] + "\n")

        return str(path)

    def export_json(self, filename=None):
        if filename is None:
            filename = (
                "ninja_logs_"
                + datetime.now().strftime("%Y%m%d_%H%M%S")
                + ".json"
            )

        path = self.log_directory / filename

        with path.open("w", encoding="utf-8") as file:
            json.dump(
                self.get_logs(),
                file,
                indent=4,
                ensure_ascii=False
            )

        return str(path)

    def count(self, level=None):
        return len(self.get_logs(level))

    def latest(self, limit=20):
        return self.get_logs()[-max(0, int(limit)):]

    def get_summary(self):
        logs = self.get_logs()

        return {
            "total": len(logs),
            "info": sum(x["level"] == "INFO" for x in logs),
            "success": sum(x["level"] == "SUCCESS" for x in logs),
            "warning": sum(x["level"] == "WARNING" for x in logs),
            "error": sum(x["level"] == "ERROR" for x in logs)
        }
