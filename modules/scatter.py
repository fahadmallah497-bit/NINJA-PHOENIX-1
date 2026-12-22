
import re
from pathlib import Path


class ScatterAnalyzer:
    """Safe MediaTek scatter file parser and validator."""

    REQUIRED_FIELDS = (
        "partition_name",
        "file_name",
        "is_download",
        "linear_start_addr",
        "physical_start_addr",
        "partition_size",
        "region",
    )

    def analyze(self, file_path):
        path = Path(file_path)

        if not path.is_file():
            return {
                "success": False,
                "error": "Scatter file not found."
            }

        if path.suffix.lower() != ".txt":
            return {
                "success": False,
                "error": "Select an MTK scatter TXT file."
            }

        try:
            if path.stat().st_size > 2 * 1024 * 1024:
                return {
                    "success": False,
                    "error": "Scatter file exceeds 2 MB limit."
                }

            content = path.read_text(
                encoding="utf-8",
                errors="replace"
            )

            return self.parse(content)

        except OSError as error:
            return {
                "success": False,
                "error": str(error)
            }

    def parse(self, content):
        if not isinstance(content, str) or not content.strip():
            return {
                "success": False,
                "error": "Scatter file is empty."
            }

        sections = re.split(
            r"(?=^\s*-\s*partition_index\s*:)",
            content,
            flags=re.MULTILINE
        )

        partitions = []

        for section in sections:
            if not re.search(
                r"^\s*-\s*partition_index\s*:",
                section,
                re.MULTILINE
            ):
                continue

            data = {}

            for line in section.splitlines():
                match = re.match(
                    r"^\s*([A-Za-z0-9_]+)\s*:\s*(.*?)\s*$",
                    line
                )

                if match:
                    key, value = match.groups()
                    data[key] = value

            if not data.get("partition_name"):
                continue

            partitions.append({
                "name": data.get("partition_name", ""),
                "file": data.get("file_name", ""),
                "download": data.get("is_download", ""),
                "linear_address": data.get(
                    "linear_start_addr", ""
                ),
                "physical_address": data.get(
                    "physical_start_addr", ""
                ),
                "size": data.get("partition_size", ""),
                "region": data.get("region", ""),
                "storage": data.get("storage", ""),
                "raw": data
            })

        if not partitions:
            return {
                "success": False,
                "error": "No valid partition entries found."
            }

        names = [item["name"] for item in partitions]

        duplicates = sorted({
            name for name in names
            if names.count(name) > 1
        })

        missing_fields = []

        for item in partitions:
            missing = [
                field for field in self.REQUIRED_FIELDS
                if field not in item["raw"]
            ]

            if missing:
                missing_fields.append({
                    "partition": item["name"],
                    "missing": missing
                })

        return {
            "success": True,
            "partition_count": len(partitions),
            "partitions": partitions,
            "duplicate_names": duplicates,
            "missing_fields": missing_fields,
            "validation": (
                "Review required fields and firmware compatibility."
            ),
            "flash_allowed": False
        }

    def export_report(self, result, output_path):
        import json

        try:
            Path(output_path).write_text(
                json.dumps(
                    result,
                    indent=4,
                    ensure_ascii=False
                ),
                encoding="utf-8"
            )

            return {
                "success": True,
                "path": str(output_path)
            }

        except OSError as error:
            return {
                "success": False,
                "error": str(error)
            }
            
