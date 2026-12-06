"""Build the read-only SQL used by the dashboard.

Each query function returns (sql, params). MySQL Connector binds the values in
params to the %s placeholders. Table and column names come from this module.
"""

# Both facts use the same booking cohort and shared dimensions.
COMMON_JOINS = """\
JOIN dim_date AS d ON d.date_key = f.booking_date_key
JOIN dim_hotel AS h ON h.hotel_key = f.hotel_key
JOIN dim_room_type AS r ON r.room_type_key = f.room_type_key
JOIN dim_booking_channel AS c ON c.booking_channel_key = f.booking_channel_key
JOIN dim_customer_type AS u ON u.customer_type_key = f.customer_type_key
JOIN dim_meal_plan AS m ON m.meal_plan_key = f.meal_plan_key"""

BOOKING_FROM = f"""\
FROM fact_booking AS f
{COMMON_JOINS}
JOIN dim_booking_status AS s ON s.booking_status_key = f.booking_status_key
JOIN dim_payment_method AS p ON p.payment_method_key = f.payment_method_key"""

STAY_FROM = f"""\
FROM fact_stay AS f
{COMMON_JOINS}"""

FACT_SOURCES = {'booking': BOOKING_FROM, 'stay': STAY_FROM}

# Dashboard labels map to columns on the joined tables.
FILTER_COLUMNS = {
    'Hotel': 'h.hotel_name',
    'Hotel type': 'h.hotel_type',
    'City': 'h.city',
    'Room type': 'r.room_type',
    'Channel': 'c.booking_channel',
    'Customer type': 'u.customer_type',
}
FILTER_OPTIONS = {
    'Hotel': ('dim_hotel', 'hotel_name'),
    'Hotel type': ('dim_hotel', 'hotel_type'),
    'City': ('dim_hotel', 'city'),
    'Room type': ('dim_room_type', 'room_type'),
    'Channel': ('dim_booking_channel', 'booking_channel'),
    'Customer type': ('dim_customer_type', 'customer_type'),
}

DATE_RANGE = """\
SELECT MIN(booking_date_key) AS first_date,
       MAX(booking_date_key) AS last_date
FROM fact_booking"""

# Keep the canceled count identical for the KPI and channel rate.
CANCELED_BOOKINGS = """SUM(CASE WHEN s.booking_status = 'Canceled'
                 THEN f.booking_count ELSE 0 END)"""

BOOKING_KPI = f"""\
SELECT COALESCE(SUM(f.booking_count), 0) AS bookings,
       COALESCE({CANCELED_BOOKINGS}, 0) AS canceled,
       COALESCE(SUM(CASE WHEN s.booking_status = 'No-Show'
                         THEN f.booking_count ELSE 0 END), 0) AS no_show,
       COALESCE(SUM(CASE WHEN s.booking_status = 'Check-In'
                         THEN f.booking_count ELSE 0 END), 0) AS check_in,
       COALESCE(SUM(f.source_revenue_amount), 0) AS revenue,
       COALESCE(SUM(CASE WHEN s.booking_status = 'Check-In'
                         THEN f.source_revenue_amount ELSE 0 END), 0) AS check_in_revenue,
       AVG(f.lead_time_days) AS lead_time"""

STAY_KPI = """\
SELECT COALESCE(SUM(f.stay_count), 0) AS stays,
       COALESCE(SUM(f.recorded_total_guests), 0) AS guests,
       COALESCE(SUM(f.scheduled_nights), 0) AS nights,
       COALESCE(SUM(f.booked_rooms), 0) AS rooms,
       COALESCE(SUM(f.booked_rooms * f.scheduled_nights), 0) AS room_nights,
       COALESCE(SUM(f.recorded_adults), 0) AS adults,
       COALESCE(SUM(f.recorded_children), 0) AS children,
       COALESCE(SUM(f.scheduled_weekend_nights), 0) AS weekend_nights"""

KPI_SELECTS = {'booking': BOOKING_KPI, 'stay': STAY_KPI}
CATEGORIES = {
    **FILTER_COLUMNS,
    'Status': 's.booking_status',
    'Payment': 'p.payment_method',
    'Meal plan': 'm.meal_plan',
    'Lead time': 'f.lead_time_days',
    'Scheduled nights': 'f.scheduled_nights',
    'Weekend nights': 'f.scheduled_weekend_nights',
}
MEASURES = {
    'bookings': 'SUM(f.booking_count)',
    'stays': 'SUM(f.stay_count)',
    'revenue': 'SUM(f.source_revenue_amount)',
    'cancellation_rate': f'100.0 * {CANCELED_BOOKINGS} / NULLIF(SUM(f.booking_count), 0)',
}
DURATION_CATEGORIES = {'Lead time', 'Scheduled nights', 'Weekend nights'}


def filter_options_query(name):
    """List the values available in one sidebar filter."""
    table, column = FILTER_OPTIONS[name]
    sql = f"""\
SELECT DISTINCT {column} AS value
FROM {table}
ORDER BY value"""
    return sql, ()


def where_clause(filters):
    """Build the common booking-date filter, then add selected dimensions."""
    conditions = ['f.booking_date_key BETWEEN %s AND %s']
    values = [filters['start'], filters['end']]

    for name, column in FILTER_COLUMNS.items():
        selected_value = filters.get(name)
        if selected_value:
            conditions.append(f'{column} = %s')
            values.append(selected_value)

    where = 'WHERE ' + '\n  AND '.join(conditions)
    return where, tuple(values)


def kpi_query(fact, filters):
    """Return one aggregate row for the KPI cards."""
    where, params = where_clause(filters)
    sql = f'{KPI_SELECTS[fact]}\n{FACT_SOURCES[fact]}\n{where}'
    return sql, params


def group_query(fact, category, measure, filters):
    """Return one row per category. A property is identified by name and city."""
    where, params = where_clause(filters)
    source = FACT_SOURCES[fact]
    expression = MEASURES[measure]

    if category == 'Property':
        sql = f"""\
SELECT h.hotel_name AS hotel, h.city AS city, {expression} AS value
{source}
{where}
GROUP BY h.hotel_name, h.city
ORDER BY value DESC, hotel, city"""
        return sql, params

    column = CATEGORIES[category]
    order = 'category' if category in DURATION_CATEGORIES else 'value DESC, category'
    sql = f"""\
SELECT {column} AS category, {expression} AS value
{source}
{where}
GROUP BY {column}
ORDER BY {order}"""
    return sql, params


def monthly_query(fact, measure, filters, arrival=False):
    """Group the selected bookings by booking month or scheduled arrival month."""
    source = FACT_SOURCES[fact]
    date_alias = 'd'
    if arrival:
        # This changes the chart's date grouping. WHERE still uses booking date.
        source += '\nJOIN dim_date AS a ON a.date_key = f.scheduled_check_in_date_key'
        date_alias = 'a'

    where, params = where_clause(filters)
    sql = f"""\
SELECT {date_alias}.year AS year,
       {date_alias}.month_number AS month,
       {MEASURES[measure]} AS value
{source}
{where}
GROUP BY {date_alias}.year, {date_alias}.month_number
ORDER BY year, month"""
    return sql, params
