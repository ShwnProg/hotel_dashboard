-- Run in hotel_dw. All statements are read-only.

-- Roll-up
SELECT d.year, SUM(b.booking_count) AS bookings
 FROM fact_booking b
JOIN dim_date d ON d.date_key = b.booking_date_key
GROUP BY d.year;

-- Drill-down
SELECT d.month_number AS month_no, SUM(b.booking_count) AS bookings
 FROM fact_booking b
JOIN dim_date d ON d.date_key = b.booking_date_key
WHERE d.year = 2024
GROUP BY d.month_number
ORDER BY d.month_number;

-- Slice
SELECT s.booking_status, COUNT(*) AS bookings
 FROM fact_booking b
JOIN dim_booking_status s ON s.booking_status_key = b.booking_status_key
WHERE s.booking_status = 'Canceled'
GROUP BY s.booking_status;

-- Dice
SELECT h.city, r.room_type, COUNT(*) AS bookings
 FROM fact_booking b
JOIN dim_date d ON d.date_key = b.booking_date_key
JOIN dim_hotel h ON h.hotel_key = b.hotel_key
JOIN dim_room_type r ON r.room_type_key = b.room_type_key
WHERE d.year = 2024 AND d.quarter = 1
  AND h.city IN ('Goa', 'Mumbai')
  AND r.room_type IN ('Suite', 'Deluxe')
GROUP BY h.city, r.room_type
ORDER BY h.city, r.room_type;

-- Pivot
SELECT c.booking_channel,
  SUM(CASE WHEN s.booking_status = 'Check-In' THEN 1 ELSE 0 END) AS arrivals,
  SUM(CASE WHEN s.booking_status = 'Canceled' THEN 1 ELSE 0 END) AS canceled,
  SUM(CASE WHEN s.booking_status = 'No-Show' THEN 1 ELSE 0 END) AS no_shows,
  COUNT(*) AS total
 FROM fact_booking b
JOIN dim_booking_status s ON s.booking_status_key = b.booking_status_key
JOIN dim_booking_channel c ON c.booking_channel_key = b.booking_channel_key
GROUP BY c.booking_channel
ORDER BY total DESC;
