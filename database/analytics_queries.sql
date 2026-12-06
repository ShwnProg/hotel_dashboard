-- Run individually in MySQL Workbench. These are unfiltered reviewer examples.
USE hotel_dw;
-- Booking status counts, denominator for outcome rates.
SELECT s.booking_status, SUM(b.booking_count) AS total_bookings
FROM fact_booking AS b JOIN dim_booking_status AS s ON b.booking_status_key=s.booking_status_key
GROUP BY s.booking_status ORDER BY total_bookings DESC;
-- Cancellation rate: never filter away the denominator.
SELECT 100.0 * SUM(CASE WHEN s.booking_status='Canceled' THEN b.booking_count ELSE 0 END)
 / NULLIF(SUM(b.booking_count),0) AS cancellation_rate
FROM fact_booking AS b JOIN dim_booking_status AS s ON b.booking_status_key=s.booking_status_key;
-- Monthly booking trend (booking date, not check-in date).
SELECT d.year, d.month_number, SUM(b.booking_count) AS bookings
FROM fact_booking AS b JOIN dim_date AS d ON b.booking_date_key=d.date_key
GROUP BY d.year,d.month_number ORDER BY d.year,d.month_number;
-- Scheduled stay measures, not completed stay measures.
SELECT SUM(stay_count) AS recorded_stays, SUM(recorded_total_guests) AS recorded_guests,
 SUM(scheduled_nights)/NULLIF(SUM(stay_count),0) AS average_scheduled_nights,
 SUM(booked_rooms*scheduled_nights) AS scheduled_room_nights FROM fact_stay;
-- Revenue includes all statuses. Currency is not specified in the data.
SELECT SUM(source_revenue_amount) AS reported_revenue FROM fact_booking;
-- Hotel property is identified by name AND city.
SELECT h.hotel_name,h.city,SUM(b.source_revenue_amount) AS reported_revenue
FROM fact_booking AS b JOIN dim_hotel AS h ON b.hotel_key=h.hotel_key
GROUP BY h.hotel_name,h.city ORDER BY reported_revenue DESC;
