# Hotel Analytics | Data Warehouse Dashboard

A read-only academic business intelligence application. Python + Streamlit + MySQL Connector + Pandas + Plotly. The application reads `hotel_dw` only, with no raw CSV fallback and no schema changes.

## Quick start (Windows PowerShell)

1. Install Python 3.12, MySQL Server 8.0 and MySQL Workbench. Open the folder containing `app.py` in VS Code.
2. If the `hotel_dw` schema already contains your project data, **do not re-import**. Run `database/validation.sql` (raw/staging checks need those schemas). If starting on a fresh instance, create `hotel_dw` in Workbench, select it as default, open `source/hotel_dw.sql` and execute. This dump contains DROP TABLE commands; never import it over an existing database without a backup and explicit approval. Raw/staging are optional for dashboard operation: import their dumps into separate fresh schemas named `raw_hotel` and `stg_hotel` only for ETL review.
3. In the project terminal:

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

If the Windows `py` launcher is unavailable, check that `python --version` shows Python 3.12 and use `python -m venv .venv`.
Create `.streamlit/secrets.toml` and enter the host, port and credentials for your own MySQL connection. Use an account with SELECT access to `hotel_dw`. Keep this local file out of Git.

```toml
[mysql]
host = "127.0.0.1"
port = 3306
user = "root"
password = "REPLACE_WITH_YOUR_MYSQL_PASSWORD"
```

Start the dashboard:

```powershell
.\.venv\Scripts\python.exe -m streamlit run app.py
```

Open the local URL printed in the terminal (normally http://localhost:8501). Ctrl+C stops the server.

## Pages and code

- `app.py`: navigation and entry point; `dashboard.py`: UI, charts and shared filters.
- `database.py`: MySQL connection, parameterized query execution and cache; `queries.py`: readable SQL; `analytics.py`: ratios and formatting.
- `pages/`: Booking, Stay and Revenue pages; Overview is in `app.py` via `dashboard.py`.
- `source/`: unchanged original dataset, dumps and Workbench models (normalized filenames).
- `database/`: manual validation and analytics queries; `tests/`: offline reconciliation and SQL tests.
- [Defense reviewer](docs/Hotel_Data_Warehouse_Reviewer.pdf) includes setup, data lineage, SQL and Python walkthroughs, practice questions and a demo checklist. See `docs/audit_results.json` for the snapshot audit and `docs/test_results.txt` for offline test results.

All pages use a booking-date cohort, with shared dimension filters. The stay arrival chart groups by scheduled check-in date within that cohort. Booking status is displayed in charts rather than used as a global filter, to preserve denominator consistency. Hotel-name filters include all cities with that name; select City to narrow to a property. Revenue currency is not specified; reported amounts are not profit or collected cash. Recorded check-ins do not establish completed stays. No occupancy or RevPAR without room inventory. Zero-denominator rates are N/A.

## Debugging

- To trace a result, start with the page function in `dashboard.py`, find its query in `queries.py`, then follow `run_query()` in `database.py`.
- A dashboard error names the section that failed and shows the MySQL error number when available. The terminal logs the query label and error code.
- Connection error: start MySQL, check credentials, port, schema name and SELECT permissions.
- Missing table: inspect schema in Workbench and verify all ten warehouse tables exist.
- Package errors: activate the virtual environment and install requirements.
- Unexpected numbers: clear filters and select Refresh data (clears the five-minute query cache). Run `database/analytics_queries.sql` to compare.
- Run offline tests: `python -m unittest discover -s tests -v`. Run full snapshot audit: `python tests/snapshot_audit.py`.

## Verification

The snapshot audit and offline tests load the original INSERT values into temporary SQLite tables. The dashboard runs its queries through MySQL Connector against `hotel_dw`. The reviewer examples were checked against local MySQL. Each groupmate can verify their installation by comparing the full-dataset totals in the reviewer after resetting the dashboard filters.

To regenerate the reviewer (optional, not required for running the dashboard): `python -m pip install reportlab`, then `python docs/build_reviewer.py`.
