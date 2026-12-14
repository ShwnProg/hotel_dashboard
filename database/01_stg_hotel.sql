-- MySQL 8. Run the whole file in Workbench.
-- Initial load. Reruns add missing keys and preserve existing records.
CREATE DATABASE IF NOT EXISTS stg_hotel;
USE stg_hotel;

CREATE TABLE IF NOT EXISTS `stg_booking` (
  `booking_id` varchar(32) NOT NULL,
  `hotel_name` varchar(120) NOT NULL,
  `hotel_type` varchar(40) NOT NULL,
  `city` varchar(80) NOT NULL,
  `booking_date` date NOT NULL,
  `check_in_date` date NOT NULL,
  `check_out_date` date NOT NULL,
  `nights_stayed` int NOT NULL,
  `room_type` varchar(40) NOT NULL,
  `room_price_per_night` decimal(14,2) NOT NULL,
  `number_of_rooms` int NOT NULL,
  `adults` int NOT NULL,
  `children` int NOT NULL,
  `total_guests` int NOT NULL,
  `booking_channel` varchar(60) NOT NULL,
  `customer_type` varchar(40) NOT NULL,
  `meal_plan` varchar(40) NOT NULL,
  `payment_method` varchar(40) NOT NULL,
  `booking_status` varchar(20) NOT NULL,
  `discount_pct` decimal(14,2) NOT NULL,
  `occupancy_rate` decimal(5,2) NOT NULL,
  `extra_service_charges` decimal(14,2) NOT NULL,
  `taxes` decimal(14,2) NOT NULL,
  `holiday_flag` tinyint NOT NULL,
  `season` varchar(12) NOT NULL,
  `customer_rating` decimal(3,1) NOT NULL,
  `lead_time_days` int NOT NULL,
  `weekend_nights` int NOT NULL,
  `revenue` decimal(14,2) NOT NULL,
  PRIMARY KEY (`booking_id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

-- Convert the CSV dates from month/day/year and trim text.
INSERT INTO stg_booking
SELECT TRIM(Booking_ID), TRIM(Hotel_Name), TRIM(Hotel_Type), TRIM(City),
       STR_TO_DATE(Booking_Date, '%m/%d/%Y'),
       STR_TO_DATE(Check_In_Date, '%m/%d/%Y'),
       STR_TO_DATE(Check_Out_Date, '%m/%d/%Y'),
       Nights_Stayed, TRIM(Room_Type), Room_Price_Per_Night,
       Number_of_Rooms, Adults, Children, Total_Guests,
       TRIM(Booking_Channel), TRIM(Customer_Type), TRIM(Meal_Plan),
       TRIM(Payment_Method), TRIM(Booking_Status), Discount,
       Occupancy_Rate, Extra_Service_Charges, Taxes, Holiday,
       TRIM(Season), Customer_Rating, Lead_Time, Weekend_Stay, Revenue
FROM raw_hotel.raw_booking r
WHERE NOT EXISTS (
    SELECT 1 FROM stg_booking s WHERE s.booking_id = TRIM(r.Booking_ID)
);

-- Expect 10000 rows and zero inconsistent records.
SELECT COUNT(*) AS staging_rows,
       SUM(DATEDIFF(check_out_date, check_in_date) <> nights_stayed
           OR DATEDIFF(check_in_date, booking_date) <> lead_time_days
           OR adults + children <> total_guests) AS inconsistent_rows
FROM stg_booking;
