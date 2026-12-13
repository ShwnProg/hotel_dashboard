SELECT booking_status, count(*),sum(source_revenue_amount),avg(lead_time_days) FROM fact_booking b
JOIN dim_booking_status s ON s.booking_status_key = b.booking_status_key GROUP BY booking_status;

SELECT sum(stay_count),sum(recorded_total_guests),sum(booked_rooms),sum(scheduled_nights),sum(booked_rooms*scheduled_nights),sum(scheduled_weekend_nights) FROM fact_stay;

SELECT avg(lead_time_days),sum(source_revenue_amount) FROM fact_booking;

SELECT room_type,count(*) FROM fact_stay JOIN dim_room_type USING(room_type_key) GROUP BY room_type;

SELECT city,sum(source_revenue_amount) AS amt FROM fact_booking JOIN dim_hotel USING(hotel_key) GROUP BY city ORDER BY amt DESC LIMIT 1;

SELECT CASE WHEN lead_time_days<=7 THEN 1 WHEN lead_time_days<=30 THEN 2 WHEN lead_time_days<=60 THEN 3 ELSE 4 END AS band,count(*),sum(booking_status='Canceled') FROM fact_booking b
JOIN dim_booking_status s ON s.booking_status_key = b.booking_status_key GROUP BY band ORDER BY band;

SELECT DISTINCT room_type FROM dim_room_type;