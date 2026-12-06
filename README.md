# Hotel Analytics | Data Warehouse Dashboard

A read-only academic business intelligence application. Python + Streamlit + MySQL Connector + Pandas + Plotly. The application reads `hotel_dw` only, with no raw CSV fallback and no schema changes.

## Quick start (Windows PowerShell)

1. Install Python 3.10–3.12, MySQL Server 8.0 and MySQL Workbench. Open this folder in VS Code.
2. If the `hotel_dw` schema already contains your project data, **do not re-import**. Run `database/validation.sql` (raw/staging checks need those schemas). If starting on a fresh instance, create `hotel_dw` in Workbench, select it as default, open `source/hotel_dw.sql` and execute. This dump contains DROP TABLE commands; never import it over an existing database without a backup and explicit approval. Raw/staging are optional for dashboard operation: import their dumps into separate fresh schemas named `raw_hotel` and `stg_hotel` only for ETL review.
3. In the project terminal:

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
Copy-Item .streamlit\secrets.example.toml .streamlit\secrets.toml
```

If activation is blocked, use `.venv\Scripts\python.exe` directly instead of `python` and `.venv\Scripts\python.exe -m streamlit run app.py` to launch. Edit `.streamlit/secrets.toml` with your MySQL user/password/port. Use a read-only account with SELECT access to `hotel_dw` when possible. Never share your secrets file.

```powershell
python -m streamlit run app.py
```

Open the local URL printed in the terminal (normally http://localhost:8501). Ctrl+C stops the server.

## Pages and code

- `app.py`: navigation and entry point; `dashboard.py`: UI, charts and shared filters.
- `database.py`: MySQL connection, parameterized query execution and cache; `queries.py`: readable SQL; `analytics.py`: ratios and formatting.
- `pages/`: Booking, Stay and Revenue pages; Overview is in `app.py` via `dashboard.py`.
- `source/`: unchanged original dataset, dumps and Workbench models (normalized filenames).
- `database/`: manual validation and analytics queries; `tests/`: offline reconciliation and SQL tests.
- `docs/Hotel_Data_Warehouse_Reviewer.pdf`: English study guide; `docs/audit_results.json`: full snapshot audit; `docs/test_results.txt`: executed test results.

All pages use a booking-date cohort, with shared dimension filters. The stay arrival chart groups by scheduled check-in date within that cohort. Booking status is displayed in charts rather than used as a global filter, to preserve denominator consistency. Hotel-name filters include all cities with that name; select City to narrow to a property. Revenue currency is not specified; reported amounts are not profit or collected cash. Recorded check-ins do not establish completed stays. No occupancy or RevPAR without room inventory. Zero-denominator rates are N/A.

## Debugging

- Connection error: start MySQL, check credentials, port, schema name and SELECT permissions.
- Missing table: inspect schema in Workbench and verify all ten warehouse tables exist.
- Package errors: activate the virtual environment and install requirements.
- Unexpected numbers: clear filters and select Refresh data (clears the five-minute query cache). Run `database/analytics_queries.sql` to compare.
- Run offline tests: `python -m unittest discover -s tests -v`. Run full snapshot audit: `python tests/snapshot_audit.py`.

## Verification boundary

The provided snapshots were audited and the application SQL exercised against temporary SQLite copies of original INSERT values, translating only parameter placeholders. SQLite is a test harness, never the dashboard's data source. The environment did not have MySQL Server, MySQL Connector or Streamlit installed and dependency installation was unavailable. Live MySQL execution, Streamlit startup and rendered browser inspection remain to be performed locally. Python syntax was compiled and offline checks were executed; do not interpret them as live integration certification.

To regenerate the reviewer (optional, not required for running the dashboard): `python -m pip install reportlab`, then `python docs/build_reviewer.py`.
