"""Streamlit dashboard for the P3 late-delivery report."""

from datetime import date

import pandas as pd
import streamlit as st

from p3_report import (
    REPORT_DATE,
    build_late_delivery_report,
    build_shipment_details,
    load_holidays,
    load_shipments,
)


st.set_page_config(page_title="Late Delivery Report", page_icon="📦", layout="wide")
st.title("Late Delivery Report")
st.caption("Shipment performance by hub, based on promised delivery deadlines.")

report_date = st.date_input("Report date", value=REPORT_DATE, max_value=date.max)

try:
    shipments = load_shipments()
    holidays = load_holidays()
    report = build_late_delivery_report(shipments, holidays, report_date)
    details = build_shipment_details(shipments, holidays, report_date)
except FileNotFoundError as exc:
    st.error(f"A required data file could not be found: {exc.filename or exc}")
    st.info("Place p3_shipments.csv and p3_holidays.txt in the repository folder and restart the app.")
    st.stop()
except (ValueError, pd.errors.ParserError, OSError) as exc:
    st.error(f"The report could not be loaded. Check the shipment and holiday files: {exc}")
    st.stop()

if report.empty:
    st.info(f"No shipments are due by the end of {report_date.strftime('%B %d, %Y').replace(' 0', ' ')}.")
    st.stop()

total_due = int(report["shipments_due"].sum())
total_on_time = int(report["delivered_on_time"].sum())
total_breached = int(report["shipments_breached"].sum())
overall_breach = total_breached / total_due * 100 if total_due else 0.0

metric_columns = st.columns(4)
metric_columns[0].metric("Shipments due", f"{total_due:,}")
metric_columns[1].metric("Delivered on time", f"{total_on_time:,}")
metric_columns[2].metric("Shipments breached", f"{total_breached:,}")
metric_columns[3].metric("Overall breach percentage", f"{overall_breach:.2f}%")

st.subheader("Hub performance")
sorted_report = report.sort_values(
    ["breach_percentage", "shipments_breached", "hub"], ascending=[False, False, True]
).reset_index(drop=True)
display_report = sorted_report.rename(columns={
    "hub": "Hub",
    "shipments_due": "Shipments due",
    "delivered_on_time": "Delivered on time",
    "shipments_breached": "Shipments breached",
    "breach_percentage": "Breach percentage",
})
st.dataframe(
    display_report,
    hide_index=True,
    width="stretch",
    column_config={"Breach percentage": st.column_config.NumberColumn(format="%.2f%%")},
)

csv_bytes = display_report.to_csv(index=False).encode("utf-8")
st.download_button(
    "Download hub report as CSV",
    data=csv_bytes,
    file_name=f"late_delivery_report_{report_date.isoformat()}.csv",
    mime="text/csv",
)

st.subheader("Shipment details")
st.caption("Only shipments whose adjusted deadline falls on or before the selected report date are shown.")
display_details = details.rename(columns={
    "shipment_id": "Shipment ID",
    "hub": "Hub",
    "original_deadline": "Original deadline",
    "adjusted_deadline": "Adjusted deadline",
    "delivery_timestamp": "Delivery timestamp",
    "status": "Breach status",
})
st.dataframe(display_details, hide_index=True, width="stretch")
