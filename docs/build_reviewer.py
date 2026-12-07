# Build the project defense reviewer with ReportLab.
from pathlib import Path
import argparse
import csv
import json
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (
    KeepTogether, PageBreak, Paragraph, Preformatted, SimpleDocTemplate,
    Spacer, Table, TableStyle,
)
from reportlab.graphics.shapes import Drawing, Line, Rect, String

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
A = json.loads((HERE / "audit_results.json").read_text(encoding="utf-8"))
REPO = "https://github.com/ShwnProg/hotel_dashboard"
BOOKING, STAY = (f"{A['counts'][name]:,}" for name in ("booking", "stay"))
CANCELED = f"{A['status']['Canceled']:,}"
NO_SHOW = f"{A['status']['No-Show']:,}"
REVENUE = f"{A['revenue']:,}"
CHECK_IN_REVENUE = f"{A['check_in_revenue']:,}"

INK = colors.HexColor("#13223A")
BLUE = colors.HexColor("#22488A")
MUTED = colors.HexColor("#485970")
BORDER = colors.HexColor("#D5DFED")
TINT = colors.HexColor("#EDF3FB")
PAPER = colors.HexColor("#F6F8FC")
WIDTH = A4[0] - 90

font_dir = Path("C:/Windows/Fonts")
if (font_dir / "arial.ttf").is_file() and (font_dir / "arialbd.ttf").is_file():
    pdfmetrics.registerFont(TTFont("Review", str(font_dir / "arial.ttf")))
    pdfmetrics.registerFont(TTFont("ReviewBold", str(font_dir / "arialbd.ttf")))
    pdfmetrics.registerFontFamily("Review", normal="Review", bold="ReviewBold")
    NORMAL, BOLD = "Review", "ReviewBold"
else:
    NORMAL, BOLD = "Helvetica", "Helvetica-Bold"

STYLES = {
    "body": ParagraphStyle("Body", fontName=NORMAL, fontSize=10.6, leading=14.8,
                           textColor=INK, spaceAfter=8),
    "intro": ParagraphStyle("Intro", fontName=NORMAL, fontSize=11.5, leading=16.2,
                            textColor=MUTED, spaceAfter=12),
    "title": ParagraphStyle("Title", fontName=BOLD, fontSize=28, leading=33,
                            textColor=INK, spaceAfter=11, keepWithNext=True),
    "sub": ParagraphStyle("Sub", fontName=BOLD, fontSize=12.2, leading=16,
                          textColor=BLUE, spaceBefore=8, spaceAfter=5, keepWithNext=True),
    "small": ParagraphStyle("Small", fontName=NORMAL, fontSize=9.4, leading=13.0,
                            textColor=INK),
    "th": ParagraphStyle("Header cell", fontName=BOLD, fontSize=9.4, leading=13,
                         textColor=BLUE),
    "code": ParagraphStyle("Code", fontName="Courier", fontSize=8.4, leading=11.6,
                           textColor=INK),
    "eyebrow": ParagraphStyle("Eyebrow", fontName=BOLD, fontSize=9.5, leading=12,
                              textColor=BLUE, spaceAfter=10, keepWithNext=True),
}
story = []


def add(text, style="body"):
    story.append(Paragraph(text, STYLES[style]))


def sub(text):
    add(text, "sub")


def mono(text):
    return f'<font name="Courier">{escape(text)}</font>'


def link(label, url):
    return f'<link href="{escape(url)}" color="#22488A"><u>{escape(label)}</u></link>'


def chapter(section, title, intro=None):
    if story:
        story.append(PageBreak())
    add(section.upper(), "eyebrow")
    add(title, "title")
    if intro:
        add(intro, "intro")


def table(headers, rows, widths, *, literal=True):
    converted = [[Paragraph(escape(h), STYLES["th"]) for h in headers]]
    for row in rows:
        converted.append([
            Paragraph(escape(str(value)) if literal else str(value), STYLES["small"])
            for value in row
        ])
    item = Table(converted, colWidths=widths, repeatRows=1, hAlign="LEFT")
    item.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), TINT),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, PAPER]),
        ("LINEBELOW", (0, 0), (-1, 0), .75, BORDER),
        ("LINEBELOW", (0, 1), (-1, -1), .4, BORDER),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LEFTPADDING", (0, 0), (-1, -1), 9),
        ("RIGHTPADDING", (0, 0), (-1, -1), 9),
        ("TOPPADDING", (0, 0), (-1, -1), 7),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 7),
    ]))
    story.extend([item, Spacer(1, 9)])


def inset(content):
    item = Table([[content]], colWidths=[WIDTH], hAlign="LEFT")
    item.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (0, 0), PAPER),
        ("BOX", (0, 0), (0, 0), .65, BORDER),
        ("LEFTPADDING", (0, 0), (0, 0), 11),
        ("RIGHTPADDING", (0, 0), (0, 0), 11),
        ("TOPPADDING", (0, 0), (0, 0), 8),
        ("BOTTOMPADDING", (0, 0), (0, 0), 8),
    ]))
    story.extend([item, Spacer(1, 9)])


def code(text):
    inset(Preformatted(text.strip(), STYLES["code"]))


def callout(text):
    inset(Paragraph(text, STYLES["small"]))


def step(number, label, text):
    add(f"<b>{number}. {label}</b> {text}")


def qa(question, answer, evidence):
    story.append(KeepTogether([
        Paragraph(question, STYLES["sub"]),
        Paragraph(answer, STYLES["body"]),
        Paragraph(f"<b>Show during defense</b> {evidence}", STYLES["small"]),
        Spacer(1, 7),
    ]))


def schema_diagram():
    d = Drawing(WIDTH, 188)

    def node(x, y, w, h, title, labels, fill):
        d.add(Rect(x, y, w, h, rx=6, ry=6, fillColor=fill, strokeColor=BORDER))
        d.add(String(x + w / 2, y + h - 18, title, textAnchor="middle",
                     fontName=BOLD, fontSize=10, fillColor=INK))
        for row, line in enumerate(labels):
            d.add(String(x + w / 2, y + h - 35 - row * 14, line, textAnchor="middle",
                         fontName=NORMAL, fontSize=9, fillColor=MUTED))

    node(10, 121, 210, 54, "fact_booking", ["All booking outcomes"], TINT)
    node(WIDTH - 220, 121, 210, 54, "fact_stay", ["Recorded Check-In bookings"], TINT)
    d.add(Line(115, 121, 115, 96, strokeColor=BLUE))
    d.add(Line(115, 96, 192, 96, strokeColor=BLUE))
    d.add(Line(WIDTH - 115, 121, WIDTH - 115, 96, strokeColor=BLUE))
    d.add(Line(WIDTH - 115, 96, WIDTH - 192, 96, strokeColor=BLUE))
    node(192, 46, WIDTH - 384, 64, "Shared dimensions", ["Date, hotel, room", "Customer, channel, meal"], colors.white)
    d.add(Line(54, 121, 54, 59, strokeColor=BLUE))
    node(10, 6, 163, 53, "Booking only", ["Status and payment"], colors.white)
    story.append(d)


def decorate(canvas, doc):
    width, height = A4
    canvas.setStrokeColor(BORDER)
    canvas.setLineWidth(.6)
    canvas.line(45, height - 45, width - 45, height - 45)
    canvas.line(45, 39, width - 45, 39)
    canvas.setFillColor(MUTED)
    canvas.setFont(BOLD, 8.4)
    canvas.drawString(45, height - 35, "HOTEL ANALYTICS")
    canvas.setFont(NORMAL, 8.4)
    canvas.drawRightString(width - 45, height - 35, "PROJECT DEFENSE REVIEWER")
    canvas.drawString(45, 25, "Hotel booking data warehouse and dashboard")
    canvas.drawRightString(width - 45, 25, f"{doc.page:02d}")


chapter("01 / Setup", "Hotel Analytics<br/>Defense Reviewer",
        "Run the group project from GitHub, trace the source data to the dashboard, and rehearse answers you can demonstrate.")
sub("Get the source code")
add(link("github.com/ShwnProg/hotel_dashboard", REPO))
add("On Windows, install Git, Python 3.12, MySQL Server 8.0, and MySQL Workbench. "
    "Open PowerShell in the parent folder where you want the project. If GitHub requires access, sign in with the account invited to the repository.")
code(fr"""
git clone {REPO}.git
cd hotel_dashboard
Get-Location
Test-Path .\app.py
Test-Path .\source\hotel_dw.sql
""")
add("Both path checks should return <b>True</b>. Open this folder in VS Code via <b>File &gt; Open Folder</b>. "
    "If you use GitHub's <b>Code &gt; Download ZIP</b>, extract it first and open the folder that directly contains app.py.")
sub("Import the database before running")
add(f"In MySQL Workbench, connect to your local server. On a fresh setup, create <b>hotel_dw</b>, select it as the default schema, "
    f"then open and execute {mono('source/hotel_dw.sql')}. The folder in this repository is named <b>source</b>. Page 2 walks through the import.")
sub("Install dependencies and set your own connection")
code(r"""
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
""")
add(f"Create {mono('.streamlit/secrets.toml')} in VS Code and enter your MySQL credentials using the example on page 2. "
    "If PowerShell cannot find py, use <b>python -m venv .venv</b> after checking that python --version shows Python 3.12.")
sub("Launch the dashboard")
code(r".\.venv\Scripts\python.exe -m streamlit run app.py")
add(f"Open {link('http://localhost:8501', 'http://localhost:8501')} or the Local URL printed in the terminal. "
    "Keep the terminal open. Press <b>Ctrl+C</b> there to stop the app.")

chapter("02 / Setup", "Import and configure MySQL",
        "Each groupmate sets up a local copy with their own MySQL login.")
step(1, "Connect in Workbench.", "Use the local connection and verify that MySQL Server is running. Remember the host, port and username you used.")
step(2, "Create the warehouse if it is missing.", "In a fresh Workbench SQL tab, run the following. If hotel_dw already contains the project tables, proceed to the count checks.")
code("CREATE DATABASE hotel_dw;")
step(3, "Select the schema and run the dump.", "Refresh <b>Schemas</b>, then double-click <b>hotel_dw</b> so it appears bold. "
     "Choose <b>File &gt; Open SQL Script</b>, open <b>source/hotel_dw.sql</b>, and use the lightning button for executing all statements with no text selected. "
     "Check the Action Output for errors and refresh the schema.")
callout("<b>Import safety.</b> The dump contains DROP TABLE statements. Use it for a fresh schema. Back up an existing warehouse before an intentional reload.")
step(4, "Verify both fact tables.", "Run this in a new Workbench query tab.")
code(f"""
USE hotel_dw;
SELECT COUNT(*) AS bookings FROM fact_booking;  -- {BOOKING}
SELECT COUNT(*) AS stays FROM fact_stay;        -- {STAY}
""")
step(5, "Set the application credentials.", "Create <b>.streamlit/secrets.toml</b> in the project root. Use the actual username and password from your MySQL connection. "
     "If the file already exists, edit it directly. This file is ignored by Git.")
code("""
[mysql]
host = "127.0.0.1"
port = 3306
user = "root"
password = "REPLACE_WITH_YOUR_MYSQL_PASSWORD"
""")
add(f"{mono('.streamlit/config.toml')} is the dashboard theme. {mono('database.py')} reads the local secrets file and uses the schema name "
    f"<b>hotel_dw</b>. Any preconfigured {mono('HOTEL_DB_*')} environment variables take precedence over the file.")
callout("If the connection fails, check the server, the host and port, the account and its SELECT access to hotel_dw. "
        "If a fact table is missing, check that the import ran in the correct schema. Raw and staging SQL files are for ETL review.")

chapter("03 / Orientation", "Find your way around",
        "Paths in this reviewer start from the folder containing app.py.")
table(["Path", "Why it matters"], [
    ("app.py", "Start here. Registers pages and prepares shared filters before running the selected page."),
    ("dashboard.py", "Page functions, sidebar inputs, KPI cards, Plotly charts, tables, and CSV exports."),
    ("queries.py", "Live SQL constants, joins, filters, metric expressions, and query builders."),
    ("database.py", "Database configuration, parameter binding, query cache, and DataFrame results."),
    ("analytics.py", "Numeric formatting, safe division, percentages, and month labels."),
    ("pages/1_Booking_Analytics.py<br/>pages/2_Stay_Analytics.py<br/>pages/3_Revenue_Analytics.py", "Page entry files that call show_booking(), show_stay(), and show_revenue()."),
    ("dashboard.css<br/>.streamlit/config.toml", "Layout and visual theme."),
    (".streamlit/secrets.toml<br/>requirements.txt", "Local MySQL credentials and the Python package list."),
    ("source/raw_booking.csv<br/>source/raw_hotel.sql<br/>source/stg_hotel.sql", "Original extract, raw database snapshot, and typed staging snapshot."),
    ("source/hotel_dw.sql<br/>source/scehma-design.mwb", "Warehouse import file and editable Workbench EER model. The filename uses scehma."),
    ("database/analytics_queries.sql<br/>database/validation.sql", "Workbench examples and checks for counts, duplicates, fact membership, and foreign keys."),
    ("docs/audit_results.json<br/>tests/snapshot_audit.py<br/>tests/test_analytics.py", "Snapshot evidence, audit script, and offline analytics tests."),
], [208, WIDTH - 208], literal=False)
sub("Reading order for defense")
add("<b>4-7</b> Source, ETL, grain and schema. <b>8-10</b> SQL walkthroughs. <b>11-13</b> Python flow and dashboard analytics. "
    "<b>14-17</b> Practice questions and model answers. <b>18</b> Live demo checklist.")

chapter("04 / Data", "Understand the raw data",
        f"The source CSV has {BOOKING} rows and {A['columns']} columns. One row is one reservation identified by Booking_ID.")
table(["Field group", "What to look for"], [
    ("Identifiers and dimensions", "Booking_ID, Hotel_Name, Hotel_Type, City, Room_Type, Booking_Channel, Customer_Type, Meal_Plan, Payment_Method, Booking_Status."),
    ("Dates and time", "Booking_Date, Check_In_Date, Check_Out_Date, Lead_Time, Nights_Stayed, Weekend_Stay."),
    ("Guests and rooms", "Number_of_Rooms, Adults, Children, Total_Guests."),
    ("Price and reported revenue", "Room_Price_Per_Night, Discount, Extra_Service_Charges, Taxes, Revenue."),
    ("Other source context", "Holiday, Season, Occupancy_Rate, Customer_Rating. These are supplied source values."),
], [144, WIDTH - 144])
with (ROOT / "source/raw_booking.csv").open(encoding="utf-8-sig", newline="") as source:
    example = next(row for row in csv.DictReader(source) if row["Booking_ID"] == "BK00002")
sub("Trace one real record")
add(f"<b>{escape(example['Booking_ID'])}</b> is a {escape(example['Booking_Status'])} booking for "
    f"{escape(example['Hotel_Name'])} in {escape(example['City'])}. It was booked on May 7, 2024, with scheduled arrival on May 28 "
    f"and departure on June 1. It records {example['Nights_Stayed']} scheduled nights and "
    f"{example['Total_Guests']} guests. Source-reported revenue is {int(example['Revenue']):,}.")
table(["Source date column", "Snapshot range"], [
    (field, " to ".join(bounds)) for field, bounds in A["date_ranges"].items()
], [199, WIDTH - 199])
sub("Quality checks to explain")
add("The snapshot audit found zero missing cells, exact duplicate rows, or duplicate booking IDs. It also checked adults plus children, "
    "scheduled nights against date differences, lead time, room counts, ratings and reported occupancy ranges.")
callout("Try explaining the grain in one sentence. For BK00002, four nights and two guests are measures on a single reservation row.")

chapter("05 / ETL", "Follow one row through ETL",
        "The before-and-after snapshots support this reconstruction of extract, transform, and load.")
table(["Stage and file", "What happened to BK00002"], [
    ("Extract<br/>source/raw_booking.csv<br/>source/raw_hotel.sql", "The source reservation and text dates appear in raw_hotel.raw_booking. CSV and raw values were reconciled by Booking_ID."),
    ("Transform<br/>source/stg_hotel.sql", "Staging uses booking_id as a primary key, standardizes names, parses the three dates to DATE and applies types such as DECIMAL. 5/7/2024 becomes 2024-05-07."),
    ("Load dimensions<br/>source/hotel_dw.sql", "Descriptive values get lookup keys. May 7 maps to date_key 20240507. The Velvet Petal Palace in Jaipur maps to a hotel_key."),
    ("Load facts<br/>source/hotel_dw.sql", "Every staged booking appears in fact_booking. Recorded Check-In bookings also appear in fact_stay. BK00002 qualifies for both."),
], [155, WIDTH - 155], literal=False)
sub("Explain the transformation")
code("""
SELECT Booking_ID AS booking_id,
       STR_TO_DATE(Booking_Date, '%m/%d/%Y') AS booking_date,
       CAST(Revenue AS DECIMAL(14, 2)) AS revenue
FROM raw_hotel.raw_booking
WHERE Booking_ID = 'BK00002';
""")
add("This read-only example reproduces transformations visible in the snapshots. The repository includes the raw, staging, and warehouse dumps. "
    "Historical ETL scripts and run logs were unavailable, so the exact command sequence and rerun behavior cannot be established from the files.")
sub("Reconcile each stage")
add(f"CSV, raw, staging, and Fact Booking each reconcile to <b>{BOOKING}</b> bookings. Fact Stay contains <b>{STAY}</b> rows, "
    f"matching the IDs with Check-In status. The other statuses are <b>{CANCELED}</b> canceled and <b>{NO_SHOW}</b> no-show.")
callout("Use tests/snapshot_audit.py and docs/audit_results.json to support these statements. Explain which rules were checked before describing data quality.")

chapter("06 / Warehouse", "Defend the grain and events",
        "State the business meaning of one row before describing keys or measures.")
table(["Fact", "Grain and qualifying event", "Measures"], [
    ("fact_booking", "One row per booking_id for every reservation. Primary event is booking creation.", "booking_count, booked rooms and guests, lead time, scheduled nights, source-reported revenue."),
    ("fact_stay", "One row per booking_id with recorded Check-In status. Secondary event is the recorded check-in.", "stay_count, recorded guests, booked rooms, scheduled nights, scheduled weekend nights."),
], [108, 218, WIDTH - 326])
sub("Why two fact tables?")
add("Fact Booking measures reservation demand and outcomes, including cancellations and no-shows. Fact Stay supports analysis of the "
    "bookings recorded as Check-In. The two event populations share booking IDs and descriptive dimensions.")
table(["Booking status", "Fact Booking", "Fact Stay"], [
    ("Check-In", "Yes", "Yes"),
    ("Canceled", "Yes", "No"),
    ("No-Show", "Yes", "No"),
], [222, 140, WIDTH - 362])
sub("How to compare the events")
add(f"Show <b>{BOOKING} bookings</b> and <b>{STAY} recorded stays</b> side by side. The recorded stays already belong to the booking population. "
    "For property-level analysis, aggregate each fact by the same property key or identity before combining the results. "
    "The Overview table combines property aggregates by hotel and city.")
sub("Primary key and foreign keys")
add("booking_id is the primary key of each fact and enforces its grain. A dimension foreign key gives analytical context. "
    "For example, hotel_key reconnects the fact to the hotel's name, type and city.")
callout("Defense shorthand. A canceled booking contributes to reservation demand and outcomes. A Check-In booking also contributes to recorded stay measures.")

chapter("07 / Warehouse", "Explain the constellation",
        "A fact constellation has multiple fact tables with shared dimensions. The model links two business processes to a common set of descriptions.")
schema_diagram()
table(["Dimension", "What it supplies", "Snapshot rows"], [
    ("dim_date", "Calendar attributes for the three date roles", A["dimension_counts"]["dim_date"]),
    ("dim_hotel", "Hotel name, hotel type and city", A["dimension_counts"]["dim_hotel"]),
    ("dim_room_type / dim_customer_type", "Room and customer classifications", "4 each"),
    ("dim_booking_channel / dim_meal_plan", "Distribution channel and meal plan", "4 each"),
    ("dim_booking_status / dim_payment_method", "Booking outcomes and payment classification", "3 / 5"),
], [204, 221, WIDTH - 425])
sub("Why three lines go to dim_date")
add("Both facts have booking_date_key, scheduled_check_in_date_key, and scheduled_check_out_date_key. "
    "Each links to dim_date.date_key and serves a different calendar question. This is a <b>role-playing dimension</b>.")
add("For BK00002, the three keys are <b>20240507</b>, <b>20240528</b>, and <b>20240601</b>. "
    "June is the departure month, and May is the booking and scheduled arrival month.")
callout(f"Open source/scehma-design.mwb in Workbench to show the EER diagram. The SQL dump declares "
        f"{len(A['foreign_errors'])} fact foreign keys. The snapshot audit found zero broken references.")

chapter("08 / SQL", "Locate the dashboard queries",
        "The app builds parameterized SELECT statements in queries.py. Workbench examples in database/analytics_queries.sql are standalone study queries.")
table(["Runtime function", "Input and result", "Where you see it"], [
    ("where_clause(filters)", "Returns SQL conditions and a tuple of values. The booking date range applies to both facts.", "Shared date and dimension filters"),
    ("kpi_query(fact, filters)", "Returns one aggregate row for the selected fact using SUM, AVG, CASE and COALESCE.", "KPI cards"),
    ("group_query(fact, category, measure, filters)", "Returns one row per category, with a selected measure. Property grouping includes hotel and city.", "Bars, outcomes and detail tables"),
    ("monthly_query(fact, measure, filters, arrival=False)", "Returns year, month and value. The arrival option adds a second date join.", "Monthly booking, stay and revenue charts"),
], [164, 225, WIDTH - 389])
sub("Read a WHERE clause before reading the chart")
code("""
WHERE f.booking_date_key BETWEEN %s AND %s
  AND h.city = %s
""")
add("For a June 2024 cohort in Jaipur, Python passes <b>(20240601, 20240630, 'Jaipur')</b>. "
    "BETWEEN includes both endpoints. All dimensions with selected values add conditions with AND. "
    "The application chooses column names from its fixed mappings and sends user values separately.")
sub("Connect a query to the UI")
code("""
# dashboard.py, booking trend on Overview
monthly('booking', 'bookings', selected)

# database.py, execute SQL and return tabular results
cursor.execute(sql, params)
return pd.DataFrame(cursor.fetchall(), columns=cursor.column_names)
""")
callout("In Workbench, use literal example values. The %s markers in the running application are filled by MySQL Connector.")

chapter("09 / SQL", "Walk through bookings and revenue",
        "Use these MySQL Workbench equivalents to explain the aggregations behind the dashboard.")
sub("KPI example | Cancellation rate")
code("""
USE hotel_dw;
SELECT SUM(f.booking_count) AS total_bookings,
       SUM(CASE WHEN s.booking_status = 'Canceled'
                THEN f.booking_count ELSE 0 END) AS canceled,
       ROUND(100.0 * SUM(CASE WHEN s.booking_status = 'Canceled'
                              THEN f.booking_count ELSE 0 END)
             / NULLIF(SUM(f.booking_count), 0), 2) AS cancellation_rate
FROM fact_booking AS f
JOIN dim_booking_status AS s USING (booking_status_key);
""")
add(f"Expected full dataset result is <b>{BOOKING}</b> bookings, <b>{CANCELED}</b> cancellations and <b>15.59%</b>. "
    "CASE isolates the numerator. The denominator includes all outcomes in the cohort. The KPI computes the percentage in analytics.py from SQL counts.")
sub("Trend example | Monthly bookings")
code("""
SELECT d.year, d.month_number, SUM(f.booking_count) AS bookings
FROM fact_booking AS f
JOIN dim_date AS d ON d.date_key = f.booking_date_key
WHERE f.booking_date_key BETWEEN 20240101 AND 20241230
GROUP BY d.year, d.month_number
ORDER BY d.year, d.month_number;
""")
add("Use year plus month to separate January in different years. For the reported revenue trend, the measure changes to "
    "<b>SUM(f.source_revenue_amount)</b> and the booking-date grouping stays the same.")
sub("Breakdown example | Why JOIN, GROUP BY, and ORDER BY")
code("""
SELECT c.booking_channel, SUM(f.booking_count) AS bookings
FROM fact_booking AS f
JOIN dim_booking_channel AS c USING (booking_channel_key)
GROUP BY c.booking_channel
ORDER BY bookings DESC;
""")
add("A channel chart joins dim_booking_channel to label each row, groups by booking_channel, then sorts the aggregate. "
    "The chart reads one summarized result per channel. COUNT(DISTINCT booking_id) helps verify grain. "
    "HAVING COUNT(*) &gt; 1 detects duplicate ID groups after aggregation.")
callout("Defense drill. Explain what happens to the cancellation denominator if WHERE keeps only canceled rows. "
        "The denominator becomes the canceled count, so the rate reads 100% whenever that count is positive.")

chapter("10 / SQL", "Walk through dates and stays",
        "A date filter chooses the booking cohort. The chart can group that cohort using a different date role.")
sub("Inspect three date roles in one booking row")
code("""
SELECT f.booking_id,
       b.calendar_date AS booking_date,
       a.calendar_date AS scheduled_check_in,
       x.calendar_date AS scheduled_check_out
FROM fact_booking AS f
JOIN dim_date AS b ON b.date_key = f.booking_date_key
JOIN dim_date AS a ON a.date_key = f.scheduled_check_in_date_key
JOIN dim_date AS x ON x.date_key = f.scheduled_check_out_date_key
WHERE f.booking_id = 'BK00002';
""")
add("Expected result is one row with 2024-05-07, 2024-05-28 and 2024-06-01. Each join matches its own key to one row in the calendar.")
sub("Scheduled arrival trend | Booking-date cohort")
code("""
SELECT a.year, a.month_number, SUM(f.stay_count) AS recorded_stays
FROM fact_stay AS f
JOIN dim_date AS a ON a.date_key = f.scheduled_check_in_date_key
WHERE f.booking_date_key BETWEEN 20240601 AND 20240630
GROUP BY a.year, a.month_number
ORDER BY a.year, a.month_number;
""")
add("This is a Workbench equivalent of monthly_query() with arrival=True and a June booking cohort. "
    "A June reservation with a July scheduled arrival can appear in July on that chart.")
sub("Validate the grain and the date links")
add("Run database/validation.sql for duplicate checks and LEFT JOIN orphan checks. Run its warehouse blocks separately when your machine "
    "only has hotel_dw. The first two statements use the raw_hotel and stg_hotel schemas.")
callout("Room nights use <b>SUM(booked_rooms * scheduled_nights)</b>. A reservation for three rooms over two scheduled nights contributes six scheduled room nights.")

chapter("11 / Python", "Trace the code from entry point",
        "Know how to follow a user action from the browser to MySQL and back to a chart.")
table(["Order", "File and symbol", "What it does"], [
    ("1", "app.py", "Sets page config, loads dashboard.css, registers navigation and displays the sidebar."),
    ("2", "dashboard.py / filters()", "Reads booking-date bounds and dimension options, then builds the selected filter dictionary."),
    ("3", "app.py / session state", "Stores selected_filters and calls page.run(). Streamlit reruns on filter changes."),
    ("4", "pages/ and dashboard.py", "The selected entry calls its show_*() function. Overview is registered directly as show_overview."),
    ("5", "dashboard.py / queries.py", "The page requests KPI, grouped, or monthly results. Query builders return SQL and parameters."),
    ("6", "database.py / run_query()", "Reads connection settings, opens MySQL, binds parameters, fetches rows into a DataFrame and closes the cursor and connection."),
    ("7", "analytics.py / dashboard.py", "Formats values with number() and percent(). Plotly renders charts, Streamlit renders the KPIs and tables, and Pandas exports CSV."),
], [48, 175, WIDTH - 223])
sub("Practice tracing the Booking trends chart")
code("""
app.py -> show_overview()
  -> monthly('booking', 'bookings', selected)
  -> monthly_query(...) returns (sql, params)
  -> query(...) -> run_query(sql, params)
  -> figure(...) -> st.plotly_chart(...)
""")
add("The monthly SQL returns year, month and value. month_labels() prepares a date for the x-axis. "
    "The y-axis uses the SQL result, so the line represents monthly totals for the same filtered bookings.")
callout("run_query() caches results for five minutes. <b>Refresh data</b> clears the query cache and reruns. "
        "<b>Reset filters</b> clears selections. Demonstrate both actions with the sidebar.")

chapter("12 / Analytics", "Explain Overview and Bookings",
        "Use the full-dataset values below after resetting filters on the supplied warehouse snapshot.")
table(["Metric", "Calculation or source", "Expected"], [
    ("Total bookings", "SUM(fact_booking.booking_count)", BOOKING),
    ("Recorded stays", "SUM(fact_stay.stay_count)", STAY),
    ("Reported revenue", "SUM(fact_booking.source_revenue_amount)", REVENUE),
    ("Cancellation rate", "Canceled bookings / all cohort bookings", "15.59%"),
    ("Recorded guests", "SUM(fact_stay.recorded_total_guests)", f"{A['guests']:,}"),
    ("Avg. scheduled stay", "Scheduled nights / recorded stays", "3.33 nights"),
], [148, 245, WIDTH - 393])
sub("Overview")
add("Use Booking trends for monthly reservation demand and Booking outcomes for the status mix. Compare reported revenue by "
    "booking month and volume by channel. Hotel performance combines booking, revenue, and stay aggregates by hotel and city.")
sub("Bookings")
add("Check-in, cancellation and no-show rates use the same booking denominator. The snapshot rates are <b>81.69%</b>, "
    "<b>15.59%</b> and <b>2.72%</b>. Average lead time uses the number of days from reservation to scheduled arrival.")
add("Compare city, hotel type, channel, customer and payment breakdowns. When discussing cancellation rate by channel, "
    "compare it with volume by channel. A high rate can come from a smaller booking base.")
callout("Analysis practice. Select a city and state the chosen cohort, the booking count and the cancellation rate. "
        "Then reset filters and describe how that city compares with the full snapshot.")

chapter("13 / Analytics", "Explain Stays and Revenue",
        "Name the fact table, the date role, and the denominator when presenting a figure.")
table(["Stay measure", "Definition", "Snapshot"], [
    ("Recorded stays", "Bookings recorded as Check-In", STAY),
    ("Recorded guests", "Total of guest counts in recorded stays", f"{A['guests']:,}"),
    ("Scheduled nights", "Sum of scheduled nights in Fact Stay", f"{A['nights']:,}"),
    ("Scheduled room nights", "Sum of booked rooms multiplied by scheduled nights", f"{A['room_nights']:,}"),
], [142, 252, WIDTH - 394])
add("Use the Stays page for scheduled arrivals, room types, guest composition, meal plans and length-of-stay distributions. "
    "Guests are counted across bookings. Scheduled nights describe planned duration.")
table(["Revenue measure", "Definition", "Snapshot"], [
    ("Reported revenue", "Source-reported amount across all booking statuses", REVENUE),
    ("Check-in associated revenue", "Source amount on bookings with Check-In status", CHECK_IN_REVENUE),
    ("Avg. revenue per booking", "Reported revenue / all cohort bookings", f"{A['revenue'] / A['counts']['booking']:,.2f}"),
    ("Avg. revenue per check-in", "Check-In amount / Check-In bookings", f"{A['check_in_revenue'] / A['counts']['stay']:,.2f}"),
], [155, 224, WIDTH - 379])
add("Revenue is reported by booking month and can be compared by type, city, room, channel, status and property. "
    "Hotel name plus city distinguishes properties in the ranking.")
sub("Know the limits of the evidence")
add("The source lacks currency metadata, payment settlement records, confirmed checkout timestamps and room inventory. "
    "Use the terms <b>reported revenue</b>, <b>recorded check-ins</b> and <b>scheduled room nights</b>. "
    "Measuring collected revenue, completed stays or inventory-based occupancy would require those additional data.")

chapter("14 / Defense practice", "Run a mock defense",
        "Work in pairs. Answer aloud before looking at pages 15-17. Give the answer, name the project evidence, then show it.")
table(["Time", "Round", "What to do"], [
    ("45 seconds", "Opening", "Describe the project, primary event, secondary event and purpose of the dashboard."),
    ("30-60 seconds each", "Panel questions", "Use the 15 prompts below. Ask your partner to interrupt with a follow-up."),
    ("3 minutes", "Live demo", "Open the app, apply a filter, explain a KPI, and show the matching query or diagram."),
], [106, 122, WIDTH - 228])
sub("Data and schema")
add("1. What problem does the warehouse and dashboard solve?<br/>"
    "2. What does one row represent in each fact table?<br/>"
    "3. What are the primary and secondary business events?<br/>"
    "4. How did the source data become warehouse data?<br/>"
    "5. Why is this a constellation schema, and why are there three date keys?")
sub("SQL and analytics")
add("6. How did you verify that 8,169 stay rows are correct?<br/>"
    "7. How did the dashboard calculate the 15.59% cancellation rate?<br/>"
    "8. Why can a June booking appear in the July arrival chart?<br/>"
    "9. How do you calculate scheduled room nights, and what does that number mean?<br/>"
    "10. Can you treat reported revenue as money collected or compute occupancy from room nights?")
sub("Python, setup, and troubleshooting")
add("11. Walk through the code from app.py to the Booking trends chart.<br/>"
    "12. How does Python safely pass filter values to MySQL?<br/>"
    "13. How do you reproduce the app from a fresh GitHub clone?<br/>"
    "14. What do you check when the dashboard cannot connect or the totals differ?<br/>"
    "15. Does the dashboard recompute ETL when you click Refresh data?")
sub("Score each answer")
add("<b>0</b> Guess or unclear. <b>1</b> Correct concept. <b>2</b> Correct concept plus a specific file, field, or number you can demonstrate.")
callout("Practical challenge. Show BK00002 and its three dates in Workbench. Then open the Stays page and explain which date picks the records and which date places them on the trend.")

chapter("15 / Answer key", "Data and schema answers",
        "Use these model answers as a starting point. Practice saying them in your own words.")
qa("1. What problem does the project solve?",
   "We organized the booking dataset into a warehouse so we can analyze demand, outcomes, recorded check-ins, and source-reported revenue "
   "with consistent filters. The dashboard lets users compare trends, categories, and properties.",
   "Overview and the flow from source/raw_booking.csv to hotel_dw.")
qa("2. What is the grain of each fact?",
   f"Fact Booking has one row per unique booking ID across all outcomes, totaling {BOOKING}. Fact Stay has one row per unique booking "
   f"recorded as Check-In, totaling {STAY}. A booking can contain multiple rooms, guests and scheduled nights.",
   "The booking_id primary key in each table and BK00002 in both facts.")
qa("3. What are the two events?",
   "Booking creation is the primary event because it establishes the reservation regardless of its eventual outcome. "
   "A recorded check-in is the secondary event. It qualifies a booking for Fact Stay.",
   "Booking outcomes, and a comparison of Check-In versus Canceled rows.")
qa("4. How did source data become warehouse data?",
   "We traced the CSV to the raw table, verified typed dates and named fields in staging, and reconciled the staged rows to fact and dimension records. "
   "The exact historical commands are unavailable. The exports and audit show the inputs, transformations and resulting records.",
   "The three SQL dumps in source/ and docs/audit_results.json.")
qa("5. Why a constellation, and why three date keys?",
   "Booking and Stay are separate facts with shared dimensions. Date is role-playing because one calendar supports booking date, "
   "scheduled check-in, and scheduled check-out through separate keys. Joining the calendar with separate aliases retrieves all three dates.",
   "The Workbench model and the three-alias SQL on page 10.")

chapter("16 / Answer key", "SQL and analytics answers")
qa("6. How did you verify 8,169 stays?",
   f"The snapshot audit compared the set of stay booking IDs with Check-In booking IDs. They match exactly. We also checked duplicates "
   f"and missing links. The three status counts add up to {BOOKING}.",
   "database/validation.sql and docs/audit_results.json.")
qa("7. How is the 15.59% cancellation rate calculated?",
   f"The filtered cohort has a total booking count and a canceled count. The full snapshot has {CANCELED} cancellations out of {BOOKING} bookings. "
   "Dividing and multiplying by 100 gives 15.59%. A zero denominator is displayed as N/A.",
   "BOOKING_KPI in queries.py and percent() in analytics.py.")
qa("8. Why can a June booking appear on July's arrival trend?",
   "The date filter selects the cohort by booking date. The Stays chart groups those selected rows by scheduled check-in month. "
   "A guest can reserve in June and have a July scheduled arrival.",
   "monthly_query(..., arrival=True) and the example SQL on page 10.")
qa("9. How are scheduled room nights computed?",
   f"For each recorded stay, multiply booked rooms by scheduled nights and sum those row results. The full snapshot gives {A['room_nights']:,}. "
   "This measures the scheduled volume of room nights in that population.",
   "STAY_KPI in queries.py and a worked example of 3 rooms times 2 nights.")
qa("10. Can you report collected revenue or actual occupancy?",
   "We can report the amount in the supplied Revenue field and identify the amount associated with Check-In bookings. "
   "Verifying collections requires settlement data and currency metadata. Calculating inventory occupancy requires available room nights and verified occupied room nights.",
   "The Revenue page, the source headers, and the metric definitions on page 13.")

chapter("17 / Answer key", "Python and setup answers")
qa("11. What runs first and what renders the trend?",
   "Streamlit starts app.py. It registers the pages and puts shared filters in session state. The Overview requests monthly booking aggregates. "
   "queries.py builds the SQL, database.py returns a DataFrame, and dashboard.py renders it with Plotly.",
   "app.py, show_overview(), monthly_query(), run_query(), and figure(), in that order.")
qa("12. How are filter values passed to MySQL?",
   "The SQL contains placeholders for selected values. cursor.execute(sql, params) binds the tuple separately. "
   "The application defines allowable dimension columns and measures in queries.py.",
   "FILTER_COLUMNS, where_clause(), and cursor.execute(sql, params).")
qa("13. How does a groupmate run it after cloning?",
   "Open the folder containing app.py. Import source/hotel_dw.sql into a fresh local hotel_dw schema, install requirements in a virtual environment, "
   "and set the local MySQL login in .streamlit/secrets.toml. Run the Streamlit command on page 1 and open its local URL.",
   "The GitHub link and setup steps on pages 1-2.")
qa("14. What do you check when a connection or total fails?",
   "For a connection, verify MySQL is running, the credentials and port match Workbench, and hotel_dw contains the fact tables. "
   "For totals, reset filters, refresh cached query results, and compare the same date cohort and measure in Workbench.",
   "The counts on page 2 and measures on pages 12-13.")
qa("15. Does Refresh data recompute ETL?",
   "It clears the cached dashboard query results and reads the existing warehouse again. The ETL snapshots were loaded separately. "
   "The dashboard queries MySQL with SELECT statements.",
   "The Refresh data branch in filters() and the read-only queries in queries.py.")

chapter("18 / Demo", "Rehearse the live demo",
        "Follow this order once on each groupmate's machine before the defense.")
step(1, "Show the setup.", "Open the GitHub project and point out app.py, source/hotel_dw.sql and the local secrets path. Keep credentials out of the screen recording.")
step(2, "Show proof of import.", f"In Workbench, verify both counts on page 2. Expected values are {BOOKING} bookings and {STAY} stays.")
step(3, "Show the data lineage.", "Open BK00002 in the CSV and run the three-date query on page 10. Explain how the same booking appears in both facts.")
step(4, "Show the dashboard.", "Open Overview, then Bookings, Stays and Revenue. State the current booking period before reading a KPI.")
step(5, "Demonstrate one filter.", "Select a city from More filters, compare a KPI, then reset. Explain how the WHERE clause changes the selected records.")
step(6, "Show the code.", "Trace the booking trend from show_overview() to monthly_query(), run_query(), and figure().")
step(7, "Close with scope.", "Explain what the team verified and what extra data would be required for collected revenue, completed stays or actual occupancy.")
sub("If something fails during the demo")
table(["Symptom", "First check"], [
    ("git clone asks for access", "Sign in to the GitHub account with repository access and verify the project URL."),
    ("ModuleNotFoundError", "Install requirements using the .venv Python executable."),
    ("Unknown database or missing tables", "Check that Workbench imported the dump into hotel_dw and completed without errors."),
    ("Access denied / cannot connect", "Verify MySQL Server, user, password, host and port. Review .streamlit/secrets.toml."),
    ("Browser cannot reach localhost", "Keep Streamlit running and use the Local URL printed in the terminal."),
], [173, WIDTH - 173])
sub("Setup references")
add("GitHub Docs, " + link("Cloning a repository", "https://docs.github.com/en/repositories/creating-and-managing-repositories/cloning-a-repository")
    + ". MySQL Workbench Manual, " + link("SQL Query Toolbar", "https://dev.mysql.com/doc/workbench/en/wb-sql-editor-toolbar.html") + ".")


def main():
    parser = argparse.ArgumentParser(description="Build the project defense reviewer with ReportLab.")
    parser.add_argument("--output", type=Path, default=HERE / "Hotel_Data_Warehouse_Reviewer.pdf")
    output = parser.parse_args().output
    doc = SimpleDocTemplate(
        str(output), pagesize=A4, leftMargin=45, rightMargin=45,
        topMargin=62, bottomMargin=53, title="Hotel Analytics Defense Reviewer",
        author="Hotel Analytics Project",
    )
    doc.build(story, onFirstPage=decorate, onLaterPages=decorate)


if __name__ == "__main__":
    main()
