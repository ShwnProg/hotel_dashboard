-- Run the SELECT blocks individually in MySQL Workbench.
-- Reset the dashboard filters before comparing these full-dataset totals.
USE hotel_dw;

-- 1. Booking outcomes: one result for each status.
SELECT s.booking_status,
       SUM(b.booking_count) AS total_bookings
FROM fact_booking AS b
JOIN dim_booking_status AS s ON s.booking_status_key = b.booking_status_key
GROUP BY s.booking_status
ORDER BY total_bookings DESC;

-- 2. Cancellation rate: CASE counts canceled bookings.
-- The denominator still includes every status. NULLIF handles an empty cohort.
SELECT 100.0 * SUM(CASE WHEN s.booking_status = 'Canceled'
                        THEN b.booking_count ELSE 0 END)
             / NULLIF(SUM(b.booking_count), 0) AS cancellation_rate
FROM fact_booking AS b
JOIN dim_booking_status AS s ON s.booking_status_key = b.booking_status_key;

-- 3. Monthly reservation demand: group by the date the booking was made.
SELECT d.year,
       d.month_number,
       SUM(b.booking_count) AS bookings
FROM fact_booking AS b
JOIN dim_date AS d ON d.date_key = b.booking_date_key
GROUP BY d.year, d.month_number
ORDER BY d.year, d.month_number;

-- 4. Scheduled activity for bookings recorded as Check-In.
-- Multiply rooms by nights for each reservation before adding the totals.
SELECT SUM(stay_count) AS recorded_stays,
       SUM(recorded_total_guests) AS recorded_guests,
       SUM(scheduled_nights) / NULLIF(SUM(stay_count), 0) AS average_scheduled_nights,
       SUM(booked_rooms * scheduled_nights) AS scheduled_room_nights
FROM fact_stay;

-- 5. Source-reported revenue across all booking statuses.
SELECT SUM(source_revenue_amount) AS reported_revenue
FROM fact_booking;

-- 6. Property totals: the combination of hotel name and city identifies a property.
SELECT h.hotel_name,
       h.city,
       SUM(b.source_revenue_amount) AS reported_revenue
FROM fact_booking AS b
JOIN dim_hotel AS h ON h.hotel_key = b.hotel_key
GROUP BY h.hotel_name, h.city
ORDER BY reported_revenue DESC;

-- 7. Defense example: each date key plays a different role for one booking.
SELECT b.booking_id,
       booked.calendar_date AS booking_date,
       arrival.calendar_date AS scheduled_check_in,
       departure.calendar_date AS scheduled_check_out
FROM fact_booking AS b
JOIN dim_date AS booked ON booked.date_key = b.booking_date_key
JOIN dim_date AS arrival ON arrival.date_key = b.scheduled_check_in_date_key
JOIN dim_date AS departure ON departure.date_key = b.scheduled_check_out_date_key
WHERE b.booking_id = 'BK00002';
