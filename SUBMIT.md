# How to run

Run `python -m streamlit run app.py`, then open [http://localhost:8501](http://localhost:8501).

# Assumptions I made

- The report includes shipments whose adjusted deadline is at or before the end of the selected report date.
- When a promised deadline falls on a listed hub holiday, it moves to the next date that is not listed as a holiday for that hub, keeping the original time of day.
- A shipment delivered at or before its adjusted deadline is on time. Any other due shipment, including one not yet delivered, is breached.
- Breach percentage is breached shipments divided by due shipments. Overall breach percentage uses the totals across hubs.
- Only the supplied hub holiday dates are treated as non-delivery days; no weekend rule is inferred.

# One thing the AI got wrong and how I caught it

The initial dashboard used Streamlit's deprecated `use_container_width` option. Streamlit's validation warning identified it, so I changed the tables to use `width="stretch"` and reran the dashboard check.

# One bug I hit and how I fixed it

The first `AppTest` check hit its default three-second timeout before the app finished rendering. I reran it with a 15-second timeout; it completed with no app exceptions and showed all four metrics and both tables. No application logic bug was observed during that check.

# What I would do with more time

I would confirm the holiday-deadline rule with operations, add more malformed-input and boundary-date coverage, and improve the dashboard's filtering and accessibility.
