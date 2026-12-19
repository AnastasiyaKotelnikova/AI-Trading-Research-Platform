
"""Read-only archived dashboard evidence.

Archived CSV files are not current market signals,
certified datasets, or authorized trading instructions.
"""

import csv
import io

from datetime import datetime, timezone
from hashlib import sha256
from pathlib import Path


ARCHIVE_SECTIONS = (
    "market_scanner",
    "ai_research",
    "data_quality",
)

MAX_BYTES = 50 * 1024 * 1024

MAX_COLUMNS = 500

MAX_ROWS = 1000000


def summarize_archive(content, *, source_name):

    if type(content) is not bytes:

        raise TypeError("Archive content must be bytes")

    if not content or len(content) > MAX_BYTES:

        raise ValueError("Invalid archive size")

    if (
        type(source_name) is not str
        or not source_name.strip()
    ):

        raise ValueError("Invalid archive source name")

    text = content.decode("utf-8-sig")

    reader = csv.reader(
        io.StringIO(text),
        strict=True,
    )

    header = next(reader, None)

    if (
        not header
        or len(header) > MAX_COLUMNS
        or any(not value.strip() for value in header)
        or len(set(header)) != len(header)
    ):

        raise ValueError("Invalid CSV header")

    count = 0

    for row in reader:

        if not row:
            continue

        if len(row) != len(header):

            raise ValueError("Inconsistent CSV row width")

        count += 1

        if count > MAX_ROWS:

            raise ValueError("Archive row limit exceeded")

    return {
        "source_name": source_name,
        "source_sha256": sha256(content).hexdigest(),
        "record_count": count,
        "column_count": len(header),
        "column_names": ", ".join(header),
        "file_size_bytes": len(content),
        "market_timestamp_verified": False,
        "freshness_verified": False,
        "data_quality_certified": False,
        "trading_signals_authorized": False,
        "evidence_status": "ARCHIVED_UNCERTIFIED",
    }


def discover_archives(project_root):

    root = Path(project_root).resolve(strict=True)

    history = root / "data" / "history"

    scanner = sorted(
        history.glob("*_integrated_results.csv"),
        key=lambda path: path.name,
        reverse=True,
    )

    return {
        "market_scanner":
            scanner[0] if scanner else None,
        "ai_research":
            root / "data" / "analysis" /
            "ai_ranked_signals.csv",
        "data_quality":
            root / "data" / "models" /
            "model_quality_report.csv",
    }


def read_archives(project_root):

    root = Path(project_root).resolve(strict=True)

    data_root = (root / "data").resolve()

    if not data_root.is_relative_to(root):

        raise ValueError("Data directory escapes project")

    reports = {}

    for name, path in discover_archives(root).items():

        if path is None or not path.is_file():
            continue

        resolved = path.resolve(strict=True)

        if not resolved.is_relative_to(data_root):

            raise ValueError(
                "Archive path escapes project data directory"
            )

        before = resolved.stat()

        if before.st_size > MAX_BYTES:

            raise ValueError("Archive size limit exceeded")

        with resolved.open("rb") as source:

            content = source.read(MAX_BYTES + 1)

        after = resolved.stat()

        if (
            before.st_size != after.st_size
            or before.st_mtime_ns != after.st_mtime_ns
            or len(content) != after.st_size
        ):

            raise ValueError(
                "Archive changed during reading"
            )

        report = summarize_archive(
            content,
            source_name=resolved.relative_to(
                root
            ).as_posix(),
        )

        report["file_modified_utc"] = (
            datetime.fromtimestamp(
                after.st_mtime,
                tz=timezone.utc,
            ).isoformat()
        )

        reports[name] = report

    return reports
