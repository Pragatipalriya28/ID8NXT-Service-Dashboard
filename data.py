from __future__ import annotations

import json
import math
from collections import defaultdict
from datetime import date
from pathlib import Path
from typing import Any


DATA_FILE = Path(__file__).with_name("service-usage.json")
REQUIRED_FIELDS = ("date", "service", "region", "requests", "errors", "cost_usd")


def _valid_date(value: Any) -> bool:
    if not isinstance(value, str):
        return False
    try:
        date.fromisoformat(value)
        return True
    except ValueError:
        return False


def _number(value: Any) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value)


def load_usage(path: Path = DATA_FILE) -> dict[str, Any]:
    """Load, validate and summarize usage rows without silently dropping issues."""
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ValueError(f"Could not read usage data: {exc}") from exc
    if not isinstance(raw, list):
        raise ValueError("Usage data must be a JSON array.")

    valid: list[dict[str, Any]] = []
    issues: list[dict[str, Any]] = []
    seen: set[tuple[str, str]] = set()

    for index, row in enumerate(raw, start=1):
        if not isinstance(row, dict):
            issues.append({"row": index, "type": "invalid_record", "message": "Record must be an object."})
            continue
        missing = [field for field in REQUIRED_FIELDS if field not in row or row[field] is None]
        if missing:
            issues.append({"row": index, "type": "missing_required", "message": f"Missing required fields: {', '.join(missing)}."})
            continue
        problems = []
        if not _valid_date(row["date"]): problems.append("date must use YYYY-MM-DD")
        if not isinstance(row["service"], str) or not row["service"].strip(): problems.append("service must be a non-empty string")
        if not isinstance(row["region"], str) or not row["region"].strip(): problems.append("region must be a non-empty string")
        if not _number(row["requests"]) or row["requests"] < 0: problems.append("requests must be a non-negative number")
        if not _number(row["errors"]) or row["errors"] < 0: problems.append("errors must be a non-negative number")
        if not _number(row["cost_usd"]): problems.append("cost_usd must be a finite number")
        elif row["cost_usd"] < 0: problems.append("cost_usd cannot be negative")
        if problems:
            issues.append({"row": index, "type": "invalid_record", "message": "; ".join(problems) + "."})
            continue

        # A day/service key is unique; case-folding catches capitalization-only variants.
        key = (row["date"], row["service"].strip().casefold())
        if key in seen:
            issues.append({"row": index, "type": "duplicate", "message": f"Duplicate day/service record for {row['date']} / {row['service']}; later row excluded."})
            continue
        seen.add(key)

        clean = dict(row)
        clean["service"] = row["service"].strip()
        clean["region"] = row["region"].strip()
        valid.append(clean)
        if "p95_ms" not in row or row["p95_ms"] is None:
            issues.append({"row": index, "type": "missing_optional", "message": "p95_ms is missing; usage metrics retained."})
        elif not _number(row["p95_ms"]) or row["p95_ms"] < 0:
            issues.append({"row": index, "type": "invalid_optional", "message": "p95_ms must be a non-negative number; usage metrics retained."})
            clean["p95_ms"] = None

    services = sorted({row["service"] for row in valid}, key=str.casefold)
    return {"records": valid, "services": services, "issues": issues, "source_rows": len(raw)}


def summarize(data: dict[str, Any], service: str | None = None) -> dict[str, Any]:
    records = data["records"]
    if service:
        records = [row for row in records if row["service"].casefold() == service.casefold()]
    daily: dict[str, dict[str, float]] = defaultdict(lambda: {"requests": 0, "errors": 0, "cost_usd": 0.0})
    for row in records:
        day = daily[row["date"]]
        day["requests"] += row["requests"]
        day["errors"] += row["errors"]
        day["cost_usd"] += row["cost_usd"]
    return {
        "service": service or "all",
        "kpis": {
            "total_requests": sum(row["requests"] for row in records),
            "total_errors": sum(row["errors"] for row in records),
            "total_cost_usd": round(sum(row["cost_usd"] for row in records), 2),
        },
        "daily": [{"date": day, **{key: round(value, 2) if key == "cost_usd" else int(value) for key, value in metrics.items()}} for day, metrics in sorted(daily.items())],
        "records_included": len(records),
        "issues": data["issues"],
    }
