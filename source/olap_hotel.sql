-- ============================================================================
-- Hotel Booking Data Analytics System (hotel_dw)
-- Section X: Implemented OLAP Operations (MySQL 8.0 / MySQL Workbench)
-- ============================================================================
-- Instructions for MySQL Workbench:
--   1. Run `USE hotel_dw;` first (or double-click `hotel_dw` in the Schemas pane).
--   2. Execute each query block (10.1 through 10.5) individually using
--      Ctrl+Enter (Execute Current Statement) to view and screenshot its output.
-- ============================================================================

USE hotel_dw;

-- ----------------------------------------------------------------------------
-- 10.1 ROLL-UP
-- Purpose: Summarizes booking activity and reported revenue upward across the
-- time hierarchy: Month -> Quarter -> Year -> Grand Total.
-- ----------------------------------------------------------------------------
SELECT
    IF(GROUPING(d.year) = 1, 'Grand Total', CAST(d.year AS CHAR)) AS booking_year,
    CASE
        WHEN GROUPING(d.year) = 1 THEN '-'
        WHEN GROUPING(d.quarter) = 1 THEN 'Year Subtotal'
        ELSE CONCAT('Q', d.quarter)
    END AS booking_quarter,
    CASE
        WHEN GROUPING(d.quarter) = 1 THEN '-'
        WHEN GROUPING(d.month_number) = 1 THEN 'Quarter Subtotal'
        ELSE LPAD(d.month_number, 2, '0')
    END AS booking_month,
    SUM(b.booking_count) AS total_bookings,
    SUM(b.source_revenue_amount) AS total_reported_revenue
FROM fact_booking AS b
JOIN dim_date AS d
  ON d.date_key = b.booking_date_key
GROUP BY d.year, d.quarter, d.month_number WITH ROLLUP
ORDER BY
    GROUPING(d.year), d.year,
    GROUPING(d.quarter), d.quarter,
    GROUPING(d.month_number), d.month_number;

-- ----------------------------------------------------------------------------
-- 10.2 DRILL-DOWN
-- Purpose: Moves from summarized annual totals down to quarter, month, and
-- individual calendar booking dates for 2024.
-- ----------------------------------------------------------------------------
SELECT
    d.year,
    d.quarter,
    d.month_number,
    d.month_name,
    d.calendar_date AS booking_date,
    SUM(b.booking_count) AS daily_bookings,
    SUM(b.source_revenue_amount) AS daily_reported_revenue
FROM fact_booking AS b
JOIN dim_date AS d
  ON d.date_key = b.booking_date_key
WHERE d.year = 2024
GROUP BY d.year, d.quarter, d.month_number, d.month_name, d.calendar_date
ORDER BY d.calendar_date;

-- ----------------------------------------------------------------------------
-- 10.3 SLICE
-- Purpose: Fixes one dimension to a single value (city = 'Mumbai') to compare
-- booking volume, reported revenue, and average nightly room price by hotel type.
-- ----------------------------------------------------------------------------
SELECT
    h.city,
    h.hotel_type,
    SUM(b.booking_count) AS total_bookings,
    SUM(b.source_revenue_amount) AS total_reported_revenue,
    ROUND(AVG(b.room_price_per_night), 2) AS avg_price_per_night
FROM fact_booking AS b
JOIN dim_hotel AS h
  ON h.hotel_key = b.hotel_key
WHERE h.city = 'Mumbai'
GROUP BY h.city, h.hotel_type
ORDER BY total_bookings DESC;

-- ----------------------------------------------------------------------------
-- 10.4 DICE
-- Purpose: Filters across multiple dimensions simultaneously — specific cities
-- (Mumbai, Goa), hotel types (City Hotel, Resort), and Check-In status.
-- ----------------------------------------------------------------------------
SELECT
    h.city,
    h.hotel_type,
    s.booking_status,
    SUM(b.booking_count) AS total_bookings,
    SUM(b.source_revenue_amount) AS total_reported_revenue
FROM fact_booking AS b
JOIN dim_hotel AS h
  ON h.hotel_key = b.hotel_key
JOIN dim_booking_status AS s
  ON s.booking_status_key = b.booking_status_key
WHERE h.city IN ('Mumbai', 'Goa')
  AND h.hotel_type IN ('City Hotel', 'Resort')
  AND s.booking_status = 'Check-In'
GROUP BY h.city, h.hotel_type, s.booking_status
ORDER BY h.city, total_bookings DESC;

-- ----------------------------------------------------------------------------
-- 10.5 PIVOT
-- Purpose: Uses conditional aggregation to pivot booking status categories
-- (Check-In, Canceled, No-Show) into separate columns for each hotel type.
-- ----------------------------------------------------------------------------
SELECT
    h.hotel_type,
    SUM(CASE WHEN s.booking_status = 'Check-In' THEN b.booking_count ELSE 0 END) AS check_in_bookings,
    SUM(CASE WHEN s.booking_status = 'Canceled' THEN b.booking_count ELSE 0 END) AS canceled_bookings,
    SUM(CASE WHEN s.booking_status = 'No-Show'  THEN b.booking_count ELSE 0 END) AS no_show_bookings,
    SUM(b.booking_count) AS total_bookings
FROM fact_booking AS b
JOIN dim_hotel AS h
  ON h.hotel_key = b.hotel_key
JOIN dim_booking_status AS s
  ON s.booking_status_key = b.booking_status_key
GROUP BY h.hotel_type
ORDER BY total_bookings DESC;
