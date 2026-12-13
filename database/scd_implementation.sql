-- ============================================================================
-- Hotel Booking Data Analytics System (hotel_dw)
-- Section IX: Slowly Changing Dimension (SCD) Implementation (MySQL 8.0)
-- ============================================================================
-- Implements and demonstrates SCD Type 1, SCD Type 2, and SCD Type 3 in
-- `hotel_dw` while remaining compatible with the read-only Streamlit dashboard.
--
-- Notes for MySQL Workbench:
--   - All UPDATE statements filter by Primary Key, so Workbench's default
--     SQL_SAFE_UPDATES = 1 setting will NOT trigger Error 1175.
--   - Execute each section (9.1, 9.2, 9.3) in order and screenshot the
--     verification SELECT output after each implementation.
--   - An optional rollback block is included at the bottom if you later wish
--     to restore the original baseline snapshot labels.
-- ============================================================================

USE hotel_dw;

-- ============================================================================
-- 9.1 SCD TYPE 1 (Overwrite — No Historical Tracking)
-- Target Table: dim_payment_method
-- Scenario: Standardizing a descriptive label ('Net Banking' -> 'Online Banking')
-- where preserving the old display label is unnecessary.
-- ============================================================================

-- Preview before update
SELECT payment_method_key, payment_method
FROM dim_payment_method
ORDER BY payment_method_key;

-- Overwrite the attribute in place (no history preserved)
UPDATE dim_payment_method
SET payment_method = 'Online Banking'
WHERE payment_method_key = 4;

-- Verify SCD Type 1 result
SELECT payment_method_key, payment_method
FROM dim_payment_method
ORDER BY payment_method_key;


-- ============================================================================
-- 9.2 SCD TYPE 2 (Add New Row — Full Historical Tracking)
-- Target Table: dim_hotel
-- Scenario: 'Heritage Jaipur Inn' in 'Jaipur' (hotel_key = 29) is reclassified
-- from 'Boutique Hotel' to 'Resort' effective 2025-01-01.
-- Existing 2024 bookings in fact_booking/fact_stay stay linked to hotel_key = 29
-- ('Boutique Hotel'), while future 2025+ bookings link to the new active key.
-- ============================================================================

-- Step 1: Add SCD Type 2 tracking columns and update the unique key so
-- multiple effective-dated versions of the same (hotel_name, city) are allowed.
ALTER TABLE dim_hotel
    ADD COLUMN effective_start_date DATE NOT NULL DEFAULT '2024-01-01',
    ADD COLUMN effective_end_date   DATE DEFAULT NULL,
    ADD COLUMN is_current           TINYINT(1) NOT NULL DEFAULT 1,
    DROP INDEX hotel_name,
    ADD UNIQUE KEY uq_dim_hotel_version (hotel_name, city, effective_start_date);

-- Step 2: Expire the existing version of 'Heritage Jaipur Inn' in 'Jaipur'
UPDATE dim_hotel
SET effective_end_date = '2024-12-31',
    is_current = 0
WHERE hotel_key = 29;

-- Step 3: Insert the new active dimension version effective 2025-01-01
INSERT INTO dim_hotel (
    hotel_name,
    hotel_type,
    city,
    effective_start_date,
    effective_end_date,
    is_current
)
VALUES (
    'Heritage Jaipur Inn',
    'Resort',
    'Jaipur',
    '2025-01-01',
    NULL,
    1
);

-- Verify SCD Type 2 result (shows both expired historical row and new active row)
SELECT
    hotel_key,
    hotel_name,
    hotel_type,
    city,
    effective_start_date,
    effective_end_date,
    is_current
FROM dim_hotel
WHERE hotel_name = 'Heritage Jaipur Inn'
  AND city = 'Jaipur'
ORDER BY effective_start_date;

-- Confirm historical bookings remain linked to the original classification (hotel_key = 29)
SELECT
    h.hotel_key,
    h.hotel_name,
    h.hotel_type,
    h.is_current,
    COUNT(b.booking_id) AS historical_bookings,
    COALESCE(SUM(b.source_revenue_amount), 0) AS historical_revenue
FROM dim_hotel AS h
LEFT JOIN fact_booking AS b
  ON b.hotel_key = h.hotel_key
WHERE h.hotel_name = 'Heritage Jaipur Inn'
  AND h.city = 'Jaipur'
GROUP BY h.hotel_key, h.hotel_name, h.hotel_type, h.is_current
ORDER BY h.effective_start_date;


-- ============================================================================
-- 9.3 SCD TYPE 3 (Add New Column — Limited / One-Step Historical Tracking)
-- Target Table: dim_room_type
-- Scenario: Rebranding room tier 'Standard' (room_type_key = 3) to
-- 'Classic Standard' while preserving the immediate prior category name
-- in `previous_room_type` along with the effective change date.
-- ============================================================================

-- Step 1: Add SCD Type 3 prior-value and change-date columns
ALTER TABLE dim_room_type
    ADD COLUMN previous_room_type    VARCHAR(40) DEFAULT NULL,
    ADD COLUMN effective_change_date DATE DEFAULT NULL;

-- Step 2: Shift current value into `previous_room_type` and apply new value
-- (MySQL evaluates SET assignments left-to-right.)
UPDATE dim_room_type
SET previous_room_type    = room_type,
    room_type             = 'Classic Standard',
    effective_change_date = '2025-01-01'
WHERE room_type_key = 3;

-- Verify SCD Type 3 result
SELECT
    room_type_key,
    room_type AS current_room_type,
    previous_room_type,
    effective_change_date
FROM dim_room_type
ORDER BY room_type_key;


-- ============================================================================
-- OPTIONAL: RESTORE BASELINE SNAPSHOT (Uncomment only if you want to undo the
-- sample SCD demo changes after capturing your MySQL Workbench screenshots.)
-- ============================================================================
/*
-- Revert SCD Type 1
UPDATE dim_payment_method
SET payment_method = 'Net Banking'
WHERE payment_method_key = 4;

-- Revert SCD Type 2
DELETE FROM dim_hotel
WHERE hotel_name = 'Heritage Jaipur Inn'
  AND city = 'Jaipur'
  AND effective_start_date = '2025-01-01'
  AND hotel_key > 96;

UPDATE dim_hotel
SET effective_end_date = NULL,
    is_current = 1
WHERE hotel_key = 29;

ALTER TABLE dim_hotel
    DROP INDEX uq_dim_hotel_version,
    DROP COLUMN effective_start_date,
    DROP COLUMN effective_end_date,
    DROP COLUMN is_current,
    ADD UNIQUE KEY hotel_name (hotel_name, city);

-- Revert SCD Type 3
UPDATE dim_room_type
SET room_type = 'Standard'
WHERE room_type_key = 3;

ALTER TABLE dim_room_type
    DROP COLUMN previous_room_type,
    DROP COLUMN effective_change_date;
*/
