-- MySQL 8. Run the whole file in Workbench.
-- Initial load. Reruns add missing keys and preserve existing records.
CREATE DATABASE IF NOT EXISTS hotel_dw;
USE hotel_dw;

CREATE TABLE IF NOT EXISTS `dim_booking_channel` (
  `booking_channel_key` int NOT NULL AUTO_INCREMENT,
  `booking_channel` varchar(60) NOT NULL,
  PRIMARY KEY (`booking_channel_key`),
  UNIQUE KEY `booking_channel` (`booking_channel`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

CREATE TABLE IF NOT EXISTS `dim_booking_status` (
  `booking_status_key` int NOT NULL AUTO_INCREMENT,
  `booking_status` varchar(20) NOT NULL,
  PRIMARY KEY (`booking_status_key`),
  UNIQUE KEY `booking_status` (`booking_status`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

CREATE TABLE IF NOT EXISTS `dim_customer_type` (
  `customer_type_key` int NOT NULL AUTO_INCREMENT,
  `customer_type` varchar(40) NOT NULL,
  PRIMARY KEY (`customer_type_key`),
  UNIQUE KEY `customer_type` (`customer_type`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

CREATE TABLE IF NOT EXISTS `dim_date` (
  `date_key` int NOT NULL,
  `calendar_date` date NOT NULL,
  `year` smallint NOT NULL,
  `quarter` tinyint NOT NULL,
  `month_number` tinyint NOT NULL,
  `month_name` varchar(12) NOT NULL,
  `day_of_month` tinyint NOT NULL,
  `day_of_week` tinyint NOT NULL,
  `day_name` varchar(12) NOT NULL,
  `is_weekend` tinyint(1) NOT NULL,
  `source_arrival_holiday_flag` tinyint(1) DEFAULT NULL,
  `source_arrival_season` varchar(12) DEFAULT NULL,
  PRIMARY KEY (`date_key`),
  UNIQUE KEY `calendar_date` (`calendar_date`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

CREATE TABLE IF NOT EXISTS `dim_hotel` (
  `hotel_key` int NOT NULL AUTO_INCREMENT,
  `hotel_name` varchar(120) NOT NULL,
  `hotel_type` varchar(40) NOT NULL,
  `city` varchar(80) NOT NULL,
  PRIMARY KEY (`hotel_key`),
  UNIQUE KEY `hotel_name` (`hotel_name`,`city`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

CREATE TABLE IF NOT EXISTS `dim_meal_plan` (
  `meal_plan_key` int NOT NULL AUTO_INCREMENT,
  `meal_plan` varchar(40) NOT NULL,
  PRIMARY KEY (`meal_plan_key`),
  UNIQUE KEY `meal_plan` (`meal_plan`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

CREATE TABLE IF NOT EXISTS `dim_payment_method` (
  `payment_method_key` int NOT NULL AUTO_INCREMENT,
  `payment_method` varchar(40) NOT NULL,
  PRIMARY KEY (`payment_method_key`),
  UNIQUE KEY `payment_method` (`payment_method`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

CREATE TABLE IF NOT EXISTS `dim_room_type` (
  `room_type_key` int NOT NULL AUTO_INCREMENT,
  `room_type` varchar(40) NOT NULL,
  PRIMARY KEY (`room_type_key`),
  UNIQUE KEY `room_type` (`room_type`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

CREATE TABLE IF NOT EXISTS `fact_booking` (
  `booking_id` varchar(32) NOT NULL,
  `booking_date_key` int NOT NULL,
  `scheduled_check_in_date_key` int NOT NULL,
  `scheduled_check_out_date_key` int NOT NULL,
  `hotel_key` int NOT NULL,
  `room_type_key` int NOT NULL,
  `customer_type_key` int NOT NULL,
  `booking_channel_key` int NOT NULL,
  `meal_plan_key` int NOT NULL,
  `booking_status_key` int NOT NULL,
  `payment_method_key` int NOT NULL,
  `booking_count` tinyint NOT NULL,
  `booked_rooms` int NOT NULL,
  `booked_adults` int NOT NULL,
  `booked_children` int NOT NULL,
  `booked_total_guests` int NOT NULL,
  `scheduled_nights` int NOT NULL,
  `scheduled_weekend_nights` int NOT NULL,
  `lead_time_days` int NOT NULL,
  `room_price_per_night` decimal(14,2) NOT NULL,
  `source_discount_value` decimal(14,2) NOT NULL,
  `source_extra_service_charges` decimal(14,2) NOT NULL,
  `source_tax_amount` decimal(14,2) NOT NULL,
  `source_revenue_amount` decimal(14,2) NOT NULL,
  `source_occupancy_rate` decimal(5,2) NOT NULL,
  `source_customer_rating` decimal(3,1) DEFAULT NULL,
  PRIMARY KEY (`booking_id`),
  KEY `booking_date_key` (`booking_date_key`),
  KEY `scheduled_check_in_date_key` (`scheduled_check_in_date_key`),
  KEY `scheduled_check_out_date_key` (`scheduled_check_out_date_key`),
  KEY `hotel_key` (`hotel_key`),
  KEY `room_type_key` (`room_type_key`),
  KEY `customer_type_key` (`customer_type_key`),
  KEY `booking_channel_key` (`booking_channel_key`),
  KEY `meal_plan_key` (`meal_plan_key`),
  KEY `booking_status_key` (`booking_status_key`),
  KEY `payment_method_key` (`payment_method_key`),
  CONSTRAINT `fact_booking_ibfk_1` FOREIGN KEY (`booking_date_key`) REFERENCES `dim_date` (`date_key`),
  CONSTRAINT `fact_booking_ibfk_10` FOREIGN KEY (`payment_method_key`) REFERENCES `dim_payment_method` (`payment_method_key`),
  CONSTRAINT `fact_booking_ibfk_2` FOREIGN KEY (`scheduled_check_in_date_key`) REFERENCES `dim_date` (`date_key`),
  CONSTRAINT `fact_booking_ibfk_3` FOREIGN KEY (`scheduled_check_out_date_key`) REFERENCES `dim_date` (`date_key`),
  CONSTRAINT `fact_booking_ibfk_4` FOREIGN KEY (`hotel_key`) REFERENCES `dim_hotel` (`hotel_key`),
  CONSTRAINT `fact_booking_ibfk_5` FOREIGN KEY (`room_type_key`) REFERENCES `dim_room_type` (`room_type_key`),
  CONSTRAINT `fact_booking_ibfk_6` FOREIGN KEY (`customer_type_key`) REFERENCES `dim_customer_type` (`customer_type_key`),
  CONSTRAINT `fact_booking_ibfk_7` FOREIGN KEY (`booking_channel_key`) REFERENCES `dim_booking_channel` (`booking_channel_key`),
  CONSTRAINT `fact_booking_ibfk_8` FOREIGN KEY (`meal_plan_key`) REFERENCES `dim_meal_plan` (`meal_plan_key`),
  CONSTRAINT `fact_booking_ibfk_9` FOREIGN KEY (`booking_status_key`) REFERENCES `dim_booking_status` (`booking_status_key`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

CREATE TABLE IF NOT EXISTS `fact_stay` (
  `booking_id` varchar(32) NOT NULL,
  `booking_date_key` int NOT NULL,
  `scheduled_check_in_date_key` int NOT NULL,
  `scheduled_check_out_date_key` int NOT NULL,
  `hotel_key` int NOT NULL,
  `room_type_key` int NOT NULL,
  `customer_type_key` int NOT NULL,
  `booking_channel_key` int NOT NULL,
  `meal_plan_key` int NOT NULL,
  `stay_count` tinyint NOT NULL,
  `recorded_adults` int NOT NULL,
  `recorded_children` int NOT NULL,
  `recorded_total_guests` int NOT NULL,
  `booked_rooms` int NOT NULL,
  `scheduled_nights` int NOT NULL,
  `scheduled_weekend_nights` int NOT NULL,
  PRIMARY KEY (`booking_id`),
  KEY `booking_date_key` (`booking_date_key`),
  KEY `scheduled_check_in_date_key` (`scheduled_check_in_date_key`),
  KEY `scheduled_check_out_date_key` (`scheduled_check_out_date_key`),
  KEY `hotel_key` (`hotel_key`),
  KEY `room_type_key` (`room_type_key`),
  KEY `customer_type_key` (`customer_type_key`),
  KEY `booking_channel_key` (`booking_channel_key`),
  KEY `meal_plan_key` (`meal_plan_key`),
  CONSTRAINT `fact_stay_ibfk_1` FOREIGN KEY (`booking_date_key`) REFERENCES `dim_date` (`date_key`),
  CONSTRAINT `fact_stay_ibfk_2` FOREIGN KEY (`scheduled_check_in_date_key`) REFERENCES `dim_date` (`date_key`),
  CONSTRAINT `fact_stay_ibfk_3` FOREIGN KEY (`scheduled_check_out_date_key`) REFERENCES `dim_date` (`date_key`),
  CONSTRAINT `fact_stay_ibfk_4` FOREIGN KEY (`hotel_key`) REFERENCES `dim_hotel` (`hotel_key`),
  CONSTRAINT `fact_stay_ibfk_5` FOREIGN KEY (`room_type_key`) REFERENCES `dim_room_type` (`room_type_key`),
  CONSTRAINT `fact_stay_ibfk_6` FOREIGN KEY (`customer_type_key`) REFERENCES `dim_customer_type` (`customer_type_key`),
  CONSTRAINT `fact_stay_ibfk_7` FOREIGN KEY (`booking_channel_key`) REFERENCES `dim_booking_channel` (`booking_channel_key`),
  CONSTRAINT `fact_stay_ibfk_8` FOREIGN KEY (`meal_plan_key`) REFERENCES `dim_meal_plan` (`meal_plan_key`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

-- Create a continuous calendar including dates with no arrivals.
SET SESSION lc_time_names = 'en_US';
INSERT INTO dim_date
WITH RECURSIVE calendar AS (
    SELECT MIN(booking_date) AS d, MAX(check_out_date) AS last_date
    FROM stg_hotel.stg_booking
    UNION ALL
    SELECT DATE_ADD(d, INTERVAL 1 DAY), last_date
    FROM calendar WHERE d < last_date
), arrivals AS (
    SELECT check_in_date, MIN(holiday_flag) AS holiday_flag, MIN(season) AS season
    FROM stg_hotel.stg_booking
    GROUP BY check_in_date
)
SELECT DATE_FORMAT(d, '%Y%m%d'), d, YEAR(d), QUARTER(d), MONTH(d),
       MONTHNAME(d), DAY(d), WEEKDAY(d) + 1, DAYNAME(d), WEEKDAY(d) >= 5,
       a.holiday_flag, a.season
FROM calendar c
LEFT JOIN arrivals a ON a.check_in_date = c.d
WHERE d IS NOT NULL AND NOT EXISTS (
    SELECT 1 FROM dim_date x WHERE x.calendar_date = c.d
);

-- Each hotel is identified by name and city.
INSERT INTO dim_hotel (hotel_name, hotel_type, city)
SELECT DISTINCT hotel_name, hotel_type, city
FROM stg_hotel.stg_booking s
WHERE NOT EXISTS (
    SELECT 1 FROM dim_hotel h WHERE h.hotel_name = s.hotel_name AND h.city = s.city
)
ORDER BY hotel_name, city;

INSERT INTO dim_room_type (room_type)
SELECT DISTINCT room_type
FROM stg_hotel.stg_booking s
WHERE NOT EXISTS (
    SELECT 1 FROM dim_room_type x WHERE x.room_type = s.room_type
)
ORDER BY room_type;

INSERT INTO dim_customer_type (customer_type)
SELECT DISTINCT customer_type
FROM stg_hotel.stg_booking s
WHERE NOT EXISTS (
    SELECT 1 FROM dim_customer_type x WHERE x.customer_type = s.customer_type
)
ORDER BY customer_type;

INSERT INTO dim_booking_channel (booking_channel)
SELECT DISTINCT booking_channel
FROM stg_hotel.stg_booking s
WHERE NOT EXISTS (
    SELECT 1 FROM dim_booking_channel x WHERE x.booking_channel = s.booking_channel
)
ORDER BY booking_channel;

INSERT INTO dim_meal_plan (meal_plan)
SELECT DISTINCT meal_plan
FROM stg_hotel.stg_booking s
WHERE NOT EXISTS (
    SELECT 1 FROM dim_meal_plan x WHERE x.meal_plan = s.meal_plan
)
ORDER BY meal_plan;

INSERT INTO dim_booking_status (booking_status)
SELECT DISTINCT booking_status
FROM stg_hotel.stg_booking s
WHERE NOT EXISTS (
    SELECT 1 FROM dim_booking_status x WHERE x.booking_status = s.booking_status
)
ORDER BY booking_status;

INSERT INTO dim_payment_method (payment_method)
SELECT DISTINCT payment_method
FROM stg_hotel.stg_booking s
WHERE NOT EXISTS (
    SELECT 1 FROM dim_payment_method x WHERE x.payment_method = s.payment_method
)
ORDER BY payment_method;

-- One row for each booking, including cancellations and no-shows.
INSERT INTO fact_booking
SELECT s.booking_id, bd.date_key, ci.date_key, co.date_key, h.hotel_key,
       r.room_type_key, c.customer_type_key, ch.booking_channel_key,
       m.meal_plan_key, bs.booking_status_key, p.payment_method_key,
       1, s.number_of_rooms, s.adults, s.children, s.total_guests,
       s.nights_stayed, s.weekend_nights, s.lead_time_days,
       s.room_price_per_night, s.discount_pct, s.extra_service_charges,
       s.taxes, s.revenue, s.occupancy_rate, s.customer_rating
FROM stg_hotel.stg_booking s
JOIN dim_date bd ON bd.calendar_date = s.booking_date
JOIN dim_date ci ON ci.calendar_date = s.check_in_date
JOIN dim_date co ON co.calendar_date = s.check_out_date
JOIN dim_hotel h ON h.hotel_name = s.hotel_name AND h.city = s.city
JOIN dim_room_type r ON r.room_type = s.room_type
JOIN dim_customer_type c ON c.customer_type = s.customer_type
JOIN dim_booking_channel ch ON ch.booking_channel = s.booking_channel
JOIN dim_meal_plan m ON m.meal_plan = s.meal_plan
JOIN dim_booking_status bs ON bs.booking_status = s.booking_status
JOIN dim_payment_method p ON p.payment_method = s.payment_method
WHERE NOT EXISTS (
    SELECT 1 FROM fact_booking f WHERE f.booking_id = s.booking_id
);

-- One row per Check-In booking. Dates and nights are scheduled values.
INSERT INTO fact_stay
SELECT b.booking_id, b.booking_date_key, b.scheduled_check_in_date_key,
       b.scheduled_check_out_date_key, b.hotel_key, b.room_type_key,
       b.customer_type_key, b.booking_channel_key, b.meal_plan_key,
       1, b.booked_adults, b.booked_children, b.booked_total_guests,
       b.booked_rooms, b.scheduled_nights, b.scheduled_weekend_nights
FROM fact_booking b
JOIN dim_booking_status s ON s.booking_status_key = b.booking_status_key
WHERE s.booking_status = 'Check-In'
  AND NOT EXISTS (
      SELECT 1 FROM fact_stay t WHERE t.booking_id = b.booking_id
  );

-- Expect 10000 bookings, 8169 stays, 96 hotels and 540 dates.
SELECT (SELECT COUNT(*) FROM fact_booking) AS bookings,
       (SELECT COUNT(*) FROM fact_stay) AS stays,
       (SELECT COUNT(*) FROM dim_hotel) AS hotels,
       (SELECT COUNT(*) FROM dim_date) AS dates;
