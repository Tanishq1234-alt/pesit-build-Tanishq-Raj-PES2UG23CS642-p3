"""Data loading and per-hub late-delivery calculations for P3."""

from __future__ import annotations

from datetime import date, datetime, time, timedelta
from pathlib import Path

import pandas as pd


REPOSITORY_DIR = Path(__file__).resolve().parent
SHIPMENTS_PATH = REPOSITORY_DIR / "p3_shipments.csv"
HOLIDAYS_PATH = REPOSITORY_DIR / "p3_holidays.txt"
REPORT_DATE = date(2026, 12, 8)
SHIPMENT_COLUMNS = ("shipment_id", "hub", "created_at", "promised_by", "delivered_at")


def _parse_timestamps(values: pd.Series) -> pd.Series:
    """Parse ISO timestamps and day/month/year timestamps, preserving blanks as NaT."""
    return pd.to_datetime(values, format="mixed", dayfirst=True, errors="raise")


def load_shipments(path: Path | str = SHIPMENTS_PATH) -> pd.DataFrame:
    """Load and validate shipment rows, including the optional delivery timestamp."""
    shipments = pd.read_csv(path, dtype={"shipment_id": "string", "hub": "string"})
    missing = set(SHIPMENT_COLUMNS) - set(shipments.columns)
    if missing:
        raise ValueError(f"Shipment data is missing required columns: {', '.join(sorted(missing))}")
    for column in ("created_at", "promised_by", "delivered_at"):
        shipments[column] = _parse_timestamps(shipments[column])
    if shipments["shipment_id"].isna().any() or shipments["hub"].isna().any():
        raise ValueError("shipment_id and hub must be present for every shipment")
    if shipments["promised_by"].isna().any():
        raise ValueError("promised_by must be present for every shipment")
    return shipments


def load_holidays(path: Path | str = HOLIDAYS_PATH) -> dict[str, set[date]]:
    """Read lines of '<hub> YYYY-MM-DD' into hub-specific holiday dates."""
    holidays: dict[str, set[date]] = {}
    with Path(path).open(encoding="utf-8") as holiday_file:
        for line_number, raw_line in enumerate(holiday_file, start=1):
            line = raw_line.split("#", 1)[0].strip()
            if not line or line.lower().startswith("hub holidays"):
                continue
            parts = line.split()
            if len(parts) != 2:
                raise ValueError(f"Invalid holiday entry on line {line_number}: {raw_line.rstrip()}")
            try:
                holiday = date.fromisoformat(parts[1])
            except ValueError as exc:
                raise ValueError(f"Invalid holiday date on line {line_number}: {parts[1]}") from exc
            holidays.setdefault(parts[0], set()).add(holiday)
    return holidays


def _adjust_deadline(deadline: pd.Timestamp, hub: str, holidays: dict[str, set[date]]) -> pd.Timestamp:
    """Move a holiday deadline forward, retaining its local time, to the next working date."""
    adjusted = deadline
    hub_holidays = holidays.get(hub, set())
    while adjusted.date() in hub_holidays:
        adjusted += timedelta(days=1)
    return adjusted


def build_late_delivery_report(
    shipments: pd.DataFrame,
    holidays: dict[str, set[date]],
    report_date: date = REPORT_DATE,
) -> pd.DataFrame:
    """Return due, on-time, breached, and breach-rate totals for each hub.

    The report includes shipments with an adjusted promised deadline on or before
    the end of ``report_date``. Undelivered shipments are breached once that
    deadline has passed. Percentages use due shipments as the denominator.
    """
    required = set(SHIPMENT_COLUMNS)
    missing = required - set(shipments.columns)
    if missing:
        raise ValueError(f"Shipment data is missing required columns: {', '.join(sorted(missing))}")
    cutoff = pd.Timestamp.combine(report_date, time.max)
    due = shipments.copy()
    due["_adjusted_deadline"] = [
        _adjust_deadline(pd.Timestamp(deadline), str(hub), holidays)
        for hub, deadline in zip(due["hub"], due["promised_by"])
    ]
    due = due.loc[due["_adjusted_deadline"] <= cutoff].copy()
    due["_on_time"] = due["delivered_at"].notna() & (due["delivered_at"] <= due["_adjusted_deadline"])

    report = due.groupby("hub", sort=True).agg(
        shipments_due=("shipment_id", "size"),
        delivered_on_time=("_on_time", "sum"),
    )
    report["delivered_on_time"] = report["delivered_on_time"].astype(int)
    report["shipments_breached"] = report["shipments_due"] - report["delivered_on_time"]
    report["breach_percentage"] = (report["shipments_breached"] / report["shipments_due"] * 100).round(2)
    report.index.name = "hub"
    return report.reset_index()


def build_shipment_details(
    shipments: pd.DataFrame,
    holidays: dict[str, set[date]],
    report_date: date = REPORT_DATE,
) -> pd.DataFrame:
    """Return due shipments with original/holiday-adjusted deadlines and status."""
    required = set(SHIPMENT_COLUMNS)
    missing = required - set(shipments.columns)
    if missing:
        raise ValueError(f"Shipment data is missing required columns: {', '.join(sorted(missing))}")
    details = shipments.copy()
    details["adjusted_deadline"] = [
        _adjust_deadline(pd.Timestamp(deadline), str(hub), holidays)
        for hub, deadline in zip(details["hub"], details["promised_by"])
    ]
    cutoff = pd.Timestamp.combine(report_date, time.max)
    details = details.loc[details["adjusted_deadline"] <= cutoff].copy()
    on_time = details["delivered_at"].notna() & (details["delivered_at"] <= details["adjusted_deadline"])
    details["status"] = on_time.map({True: "On time", False: "Breached"})
    details = details.rename(columns={"promised_by": "original_deadline", "delivered_at": "delivery_timestamp"})
    return details[[
        "shipment_id", "hub", "original_deadline", "adjusted_deadline", "delivery_timestamp", "status"
    ]].sort_values(["status", "hub", "adjusted_deadline", "shipment_id"], ascending=[True, True, True, True])


def load_late_delivery_report(
    report_date: date = REPORT_DATE,
    shipments_path: Path | str = SHIPMENTS_PATH,
    holidays_path: Path | str = HOLIDAYS_PATH,
) -> pd.DataFrame:
    """Load repository data and calculate the report in one call."""
    return build_late_delivery_report(load_shipments(shipments_path), load_holidays(holidays_path), report_date)


if __name__ == "__main__":
    print(load_late_delivery_report().to_string(index=False))
