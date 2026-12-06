-- Read-only validation in MySQL Workbench. Run against the imported schemas.
SELECT COUNT(*) AS raw_rows FROM raw_hotel.raw_booking;
SELECT COUNT(*) AS staging_rows FROM stg_hotel.stg_booking;
USE hotel_dw;
SELECT COUNT(*) AS rows_count, COUNT(DISTINCT booking_id) AS unique_ids, SUM(booking_count) AS bookings FROM fact_booking;
SELECT COUNT(*) AS rows_count, COUNT(DISTINCT booking_id) AS unique_ids, SUM(stay_count) AS stays FROM fact_stay;
SELECT booking_id, COUNT(*) AS copies FROM fact_booking GROUP BY booking_id HAVING COUNT(*) > 1;
SELECT booking_id, COUNT(*) AS copies FROM fact_stay GROUP BY booking_id HAVING COUNT(*) > 1;
-- Every stay must be associated with a Check-In booking.
SELECT t.booking_id FROM fact_stay AS t LEFT JOIN fact_booking AS b ON t.booking_id=b.booking_id
LEFT JOIN dim_booking_status AS s ON b.booking_status_key=s.booking_status_key
WHERE b.booking_id IS NULL OR s.booking_status IS NULL OR s.booking_status <> 'Check-In';
-- Every Check-In booking must have a stay row.
SELECT b.booking_id FROM fact_booking AS b JOIN dim_booking_status AS s ON b.booking_status_key=s.booking_status_key
LEFT JOIN fact_stay AS t ON b.booking_id=t.booking_id WHERE s.booking_status='Check-In' AND t.booking_id IS NULL;

-- Check fact_booking.booking_date_key: expected zero.
SELECT COUNT(*) AS orphan_rows FROM fact_booking AS f LEFT JOIN dim_date AS d ON f.booking_date_key=d.date_key WHERE d.date_key IS NULL;

-- Check fact_booking.payment_method_key: expected zero.
SELECT COUNT(*) AS orphan_rows FROM fact_booking AS f LEFT JOIN dim_payment_method AS d ON f.payment_method_key=d.payment_method_key WHERE d.payment_method_key IS NULL;

-- Check fact_booking.scheduled_check_in_date_key: expected zero.
SELECT COUNT(*) AS orphan_rows FROM fact_booking AS f LEFT JOIN dim_date AS d ON f.scheduled_check_in_date_key=d.date_key WHERE d.date_key IS NULL;

-- Check fact_booking.scheduled_check_out_date_key: expected zero.
SELECT COUNT(*) AS orphan_rows FROM fact_booking AS f LEFT JOIN dim_date AS d ON f.scheduled_check_out_date_key=d.date_key WHERE d.date_key IS NULL;

-- Check fact_booking.hotel_key: expected zero.
SELECT COUNT(*) AS orphan_rows FROM fact_booking AS f LEFT JOIN dim_hotel AS d ON f.hotel_key=d.hotel_key WHERE d.hotel_key IS NULL;

-- Check fact_booking.room_type_key: expected zero.
SELECT COUNT(*) AS orphan_rows FROM fact_booking AS f LEFT JOIN dim_room_type AS d ON f.room_type_key=d.room_type_key WHERE d.room_type_key IS NULL;

-- Check fact_booking.customer_type_key: expected zero.
SELECT COUNT(*) AS orphan_rows FROM fact_booking AS f LEFT JOIN dim_customer_type AS d ON f.customer_type_key=d.customer_type_key WHERE d.customer_type_key IS NULL;

-- Check fact_booking.booking_channel_key: expected zero.
SELECT COUNT(*) AS orphan_rows FROM fact_booking AS f LEFT JOIN dim_booking_channel AS d ON f.booking_channel_key=d.booking_channel_key WHERE d.booking_channel_key IS NULL;

-- Check fact_booking.meal_plan_key: expected zero.
SELECT COUNT(*) AS orphan_rows FROM fact_booking AS f LEFT JOIN dim_meal_plan AS d ON f.meal_plan_key=d.meal_plan_key WHERE d.meal_plan_key IS NULL;

-- Check fact_booking.booking_status_key: expected zero.
SELECT COUNT(*) AS orphan_rows FROM fact_booking AS f LEFT JOIN dim_booking_status AS d ON f.booking_status_key=d.booking_status_key WHERE d.booking_status_key IS NULL;

-- Check fact_stay.booking_date_key: expected zero.
SELECT COUNT(*) AS orphan_rows FROM fact_stay AS f LEFT JOIN dim_date AS d ON f.booking_date_key=d.date_key WHERE d.date_key IS NULL;

-- Check fact_stay.scheduled_check_in_date_key: expected zero.
SELECT COUNT(*) AS orphan_rows FROM fact_stay AS f LEFT JOIN dim_date AS d ON f.scheduled_check_in_date_key=d.date_key WHERE d.date_key IS NULL;

-- Check fact_stay.scheduled_check_out_date_key: expected zero.
SELECT COUNT(*) AS orphan_rows FROM fact_stay AS f LEFT JOIN dim_date AS d ON f.scheduled_check_out_date_key=d.date_key WHERE d.date_key IS NULL;

-- Check fact_stay.hotel_key: expected zero.
SELECT COUNT(*) AS orphan_rows FROM fact_stay AS f LEFT JOIN dim_hotel AS d ON f.hotel_key=d.hotel_key WHERE d.hotel_key IS NULL;

-- Check fact_stay.room_type_key: expected zero.
SELECT COUNT(*) AS orphan_rows FROM fact_stay AS f LEFT JOIN dim_room_type AS d ON f.room_type_key=d.room_type_key WHERE d.room_type_key IS NULL;

-- Check fact_stay.customer_type_key: expected zero.
SELECT COUNT(*) AS orphan_rows FROM fact_stay AS f LEFT JOIN dim_customer_type AS d ON f.customer_type_key=d.customer_type_key WHERE d.customer_type_key IS NULL;

-- Check fact_stay.booking_channel_key: expected zero.
SELECT COUNT(*) AS orphan_rows FROM fact_stay AS f LEFT JOIN dim_booking_channel AS d ON f.booking_channel_key=d.booking_channel_key WHERE d.booking_channel_key IS NULL;

-- Check fact_stay.meal_plan_key: expected zero.
SELECT COUNT(*) AS orphan_rows FROM fact_stay AS f LEFT JOIN dim_meal_plan AS d ON f.meal_plan_key=d.meal_plan_key WHERE d.meal_plan_key IS NULL;
