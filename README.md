# P3 Late Delivery Report

A small Streamlit dashboard that helps operations teams compare late deliveries across hubs. It reads the supplied shipment and hub-holiday files from the repository and calculates the report for a selectable date, defaulting to **2026-12-08**.

## Features and report metrics

- Hub-wise shipments due, delivered on time, shipments breached, and breach percentage.
- Overall totals and overall breach percentage across the hubs in the report.
- Hub ranking by breach percentage, with shipment-level deadlines and delivery status.
- CSV download of the hub report.
- Mixed timestamp parsing and hub-specific holiday handling through the shared data-processing module.

## Technology stack

- Python
- Pandas
- Streamlit
- `unittest` for core data-processing tests

## Installation

From the repository directory, create and activate a virtual environment, then install the dependencies:

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

## Run the application

```powershell
python -m streamlit run app.py
```

Open [http://localhost:8501](http://localhost:8501).

## Run tests

```powershell
python -m unittest discover -s tests -v
```

The files `p3_shipments.csv` and `p3_holidays.txt` must remain in the repository directory next to `app.py` and `p3_report.py`.
