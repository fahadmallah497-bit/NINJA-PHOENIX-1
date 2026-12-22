import hashlib
import json
import zipfile
from pathlib import Path


class FirmwareManager:
    """Firmware inspection and safe validation."""

    SUPPORTED_EXTENSIONS = {
        ".zip", ".bin", ".img", ".mbn",
        ".pac", ".xml", ".txt", ".json"
    }

    MAX_METADATA_SIZE = 2 * 1024 * 1024

    def inspect_file(self, file_path):
        path = Path(file_path)

        if not path.is_file():
            return {
                "success": False,
                "error": "Firmware file does not exist."
            }

        if path.suffix.lower() not in self.SUPPORTED_EXTENSIONS:
            return {
                "success": False,
                "error": "Unsupported firmware file extension."
            }

        try:
            return {
                "success": True,
                "name": path.name,
                "size": path.stat().st_size,
                "extension": path.suffix.lower(),
                "sha256": self.calculate_hash(path),
                "path": str(path.resolve())
            }

        except OSError as error:
            return {
                "success": False,
                "error": str(error)
            }

    def calculate_hash(self, file_path):
        """Calculate SHA256 without loading entire file into memory."""

        digest = hashlib.sha256()

        with open(file_path, "rb") as firmware:
            while True:
                chunk = firmware.read(1024 * 1024)

                if not chunk:
                    break

                digest.update(chunk)

        return digest.hexdigest()

    def inspect_zip(self, file_path):
        """Inspect ZIP contents without extracting them."""

        path = Path(file_path)

        if not path.is_file():
            return {
                "success": False,
                "error": "ZIP file not found."
            }

        try:
            with zipfile.ZipFile(path, "r") as archive:

                entries = archive.infolist()

                unsafe = [
                    item.filename
                    for item in entries
                    if Path(item.filename).is_absolute()
                    or ".." in Path(item.filename).parts
                ]

                if unsafe:
                    return {
                        "success": False,
                        "error": "Unsafe ZIP paths detected."
                    }

                return {
                    "success": True,
                    "files": [
                        {
                            "name": item.filename,
                            "size": item.file_size
                        }
                        for item in entries
                    ],
                    "count": len(entries)
                }

        except (zipfile.BadZipFile, OSError) as error:
            return {
                "success": False,
                "error": str(error)
            }

    def read_scatter_metadata(self, file_path):
        """Read basic MTK scatter metadata."""

        path = Path(file_path)

        if not path.is_file():
            return {
                "success": False,
                "error": "Scatter file not found."
            }

        if path.suffix.lower() != ".txt":
            return {
                "success": False,
                "error": "Expected a scatter TXT file."
            }

        try:
            if path.stat().st_size > self.MAX_METADATA_SIZE:
                return {
                    "success": False,
                    "error": "Scatter file exceeds metadata size limit."
                }

            content = path.read_text(
                encoding="utf-8",
                errors="replace"
            )

            metadata = {}

            for line in content.splitlines():
                if ":" not in line:
                    continue

                key, value = line.split(":", 1)

                key = key.strip()
                value = value.strip()

                if key in {
                    "platform",
                    "project",
                    "storage",
                    "block_size"
                }:
                    metadata[key] = value

            return {
                "success": True,
                "metadata": metadata
            }

        except OSError as error:
            return {
                "success": False,
                "error": str(error)
            }

    def compare_device(self, firmware_metadata, device_info):
        """Compare available device identity information."""

        checks = {}

        for key in ("model", "brand", "manufacturer"):
            firmware_value = str(
                firmware_metadata.get(key, "")
            ).strip().lower()

            device_value = str(
                device_info.get(key, "")
            ).strip().lower()

            if firmware_value and device_value:
                checks[key] = firmware_value == device_value
            else:
                checks[key] = None

        if any(value is False for value in checks.values()):
            status = "MISMATCH"
        elif any(value is None for value in checks.values()):
            status = "UNVERIFIED"
        else:
            status = "MATCH"

        return {
            "status": status,
            "checks": checks,
            "flash_allowed": False,
            "message": (
                "This comparison is preliminary. "
                "It does not establish firmware compatibility."
            )
        }

    def export_report(self, report, output_path):
        """Export inspection report as JSON."""

        try:
            Path(output_path).write_text(
                json.dumps(
                    report,
                    indent=4,
                    ensure_ascii=False
                ),
                encoding="utf-8"
            )

            return {
                "success": True,
                "message": "Report exported."
            }

        except OSError as error:
            return {
                "success": False,
                "error": str(error)
            }
