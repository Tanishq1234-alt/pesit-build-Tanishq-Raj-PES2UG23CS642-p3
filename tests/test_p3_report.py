import unittest
from datetime import date

import pandas as pd

from p3_report import build_late_delivery_report, build_shipment_details, load_holidays, load_shipments


class LateDeliveryReportTests(unittest.TestCase):
    def test_supplied_files_load_and_mixed_timestamps_parse(self):
        shipments = load_shipments()
        self.assertEqual(len(shipments), 34)
        mixed = shipments.loc[shipments["shipment_id"] == "SF4101", "delivered_at"].iloc[0]
        self.assertEqual(mixed, pd.Timestamp("2026-12-04 18:30"))
        self.assertTrue(pd.isna(shipments.loc[shipments["shipment_id"] == "SF4001", "delivered_at"].iloc[0]))
        self.assertEqual(load_holidays()["PNQ-HADP"], {date(2026, 12, 6)})

    def test_due_on_time_breach_undelivered_and_percentage(self):
        shipments = pd.DataFrame([
            ("on", "H", pd.Timestamp("2026-12-01"), pd.Timestamp("2026-12-07 12:00"), pd.Timestamp("2026-12-07 12:00")),
            ("late", "H", pd.Timestamp("2026-12-01"), pd.Timestamp("2026-12-07 12:00"), pd.Timestamp("2026-12-07 12:01")),
            ("open", "H", pd.Timestamp("2026-12-01"), pd.Timestamp("2026-12-07 12:00"), pd.NaT),
            ("future", "H", pd.Timestamp("2026-12-01"), pd.Timestamp("2026-12-09 12:00"), pd.NaT),
        ], columns=["shipment_id", "hub", "created_at", "promised_by", "delivered_at"])
        report = build_late_delivery_report(shipments, {}, date(2026, 12, 8)).iloc[0]
        self.assertEqual(report["shipments_due"], 3)
        self.assertEqual(report["delivered_on_time"], 1)
        self.assertEqual(report["shipments_breached"], 2)
        self.assertEqual(report["breach_percentage"], 66.67)

    def test_holiday_deadline_moves_to_next_day_same_time(self):
        shipments = pd.DataFrame([
            ("holiday", "H", pd.Timestamp("2026-12-01"), pd.Timestamp("2026-12-06 23:59"), pd.Timestamp("2026-12-07 23:59")),
            ("late", "H", pd.Timestamp("2026-12-01"), pd.Timestamp("2026-12-06 23:59"), pd.Timestamp("2026-12-08 00:01")),
        ], columns=["shipment_id", "hub", "created_at", "promised_by", "delivered_at"])
        report = build_late_delivery_report(shipments, {"H": {date(2026, 12, 6)}}, date(2026, 12, 8)).iloc[0]
        self.assertEqual(report["delivered_on_time"], 1)
        self.assertEqual(report["shipments_breached"], 1)

    def test_hub_without_due_shipments_is_not_in_report(self):
        shipments = pd.DataFrame([
            ("future", "H", pd.Timestamp("2026-12-01"), pd.Timestamp("2026-12-09"), pd.NaT),
        ], columns=["shipment_id", "hub", "created_at", "promised_by", "delivered_at"])
        self.assertTrue(build_late_delivery_report(shipments, {}, date(2026, 12, 8)).empty)

    def test_shipment_details_use_shared_holiday_adjustment_and_status(self):
        shipments = pd.DataFrame([
            ("on", "H", pd.Timestamp("2026-12-01"), pd.Timestamp("2026-12-06 23:59"), pd.Timestamp("2026-12-07 23:59")),
            ("late", "H", pd.Timestamp("2026-12-01"), pd.Timestamp("2026-12-06 23:59"), pd.NaT),
            ("future", "H", pd.Timestamp("2026-12-01"), pd.Timestamp("2026-12-09 00:00"), pd.NaT),
        ], columns=["shipment_id", "hub", "created_at", "promised_by", "delivered_at"])
        details = build_shipment_details(shipments, {"H": {date(2026, 12, 6)}}, date(2026, 12, 8))
        self.assertEqual(details["shipment_id"].tolist(), ["late", "on"])
        self.assertEqual(details.loc[details["shipment_id"] == "on", "adjusted_deadline"].iloc[0], pd.Timestamp("2026-12-07 23:59"))
        self.assertEqual(details.set_index("shipment_id").loc["late", "status"], "Breached")
        self.assertEqual(details.set_index("shipment_id").loc["on", "status"], "On time")


if __name__ == "__main__":
    unittest.main()
