"""Readable SQL. Only trusted, fixed column expressions become SQL text.
Filter VALUES are always passed separately to MySQL as parameters.
"""
BOOKING_FROM = '''FROM fact_booking AS f
JOIN dim_date AS d ON f.booking_date_key = d.date_key
JOIN dim_hotel AS h ON f.hotel_key = h.hotel_key
JOIN dim_room_type AS r ON f.room_type_key = r.room_type_key
JOIN dim_booking_channel AS c ON f.booking_channel_key = c.booking_channel_key
JOIN dim_customer_type AS u ON f.customer_type_key = u.customer_type_key
JOIN dim_meal_plan AS m ON f.meal_plan_key = m.meal_plan_key
JOIN dim_booking_status AS s ON f.booking_status_key = s.booking_status_key
JOIN dim_payment_method AS p ON f.payment_method_key = p.payment_method_key'''

STAY_FROM = '''FROM fact_stay AS f
JOIN dim_date AS d ON f.booking_date_key = d.date_key
JOIN dim_hotel AS h ON f.hotel_key = h.hotel_key
JOIN dim_room_type AS r ON f.room_type_key = r.room_type_key
JOIN dim_booking_channel AS c ON f.booking_channel_key = c.booking_channel_key
JOIN dim_customer_type AS u ON f.customer_type_key = u.customer_type_key
JOIN dim_meal_plan AS m ON f.meal_plan_key = m.meal_plan_key'''

FILTER_COLUMNS = {'Hotel': 'h.hotel_name', 'Hotel type': 'h.hotel_type', 'City': 'h.city',
                  'Room type': 'r.room_type', 'Channel': 'c.booking_channel', 'Customer type': 'u.customer_type'}
FILTER_OPTIONS = {'Hotel': ('dim_hotel', 'hotel_name'), 'Hotel type': ('dim_hotel', 'hotel_type'),
                  'City': ('dim_hotel', 'city'), 'Room type': ('dim_room_type', 'room_type'),
                  'Channel': ('dim_booking_channel', 'booking_channel'), 'Customer type': ('dim_customer_type', 'customer_type')}
DATE_RANGE = 'SELECT MIN(booking_date_key) AS first_date, MAX(booking_date_key) AS last_date FROM fact_booking'
BOOKING_KPI = '''SELECT COALESCE(SUM(f.booking_count),0) AS bookings,
 COALESCE(SUM(CASE WHEN s.booking_status = 'Canceled' THEN f.booking_count ELSE 0 END),0) AS canceled,
 COALESCE(SUM(CASE WHEN s.booking_status = 'No-Show' THEN f.booking_count ELSE 0 END),0) AS no_show,
 COALESCE(SUM(CASE WHEN s.booking_status = 'Check-In' THEN f.booking_count ELSE 0 END),0) AS check_in,
 COALESCE(SUM(f.source_revenue_amount),0) AS revenue,
 COALESCE(SUM(CASE WHEN s.booking_status = 'Check-In' THEN f.source_revenue_amount ELSE 0 END),0) AS check_in_revenue,
 AVG(f.lead_time_days) AS lead_time'''
 
STAY_KPI = '''SELECT COALESCE(SUM(f.stay_count),0) AS stays,
 COALESCE(SUM(f.recorded_total_guests),0) AS guests,
 COALESCE(SUM(f.scheduled_nights),0) AS nights,
 COALESCE(SUM(f.booked_rooms),0) AS rooms,
 COALESCE(SUM(f.booked_rooms * f.scheduled_nights),0) AS room_nights,
 COALESCE(SUM(f.recorded_adults),0) AS adults,
 COALESCE(SUM(f.recorded_children),0) AS children,
 COALESCE(SUM(f.scheduled_weekend_nights),0) AS weekend_nights'''
 
# Each category and measure is selected from this fixed whitelist, not user text.
CATEGORIES = {**FILTER_COLUMNS, 'Status': 's.booking_status', 'Payment': 'p.payment_method',
              'Meal plan': 'm.meal_plan', 'Lead time': 'f.lead_time_days',
              'Scheduled nights': 'f.scheduled_nights', 'Weekend nights': 'f.scheduled_weekend_nights'}
MEASURES = {'bookings': 'SUM(f.booking_count)', 'stays': 'SUM(f.stay_count)',
            'revenue': 'SUM(f.source_revenue_amount)',
            'cancellation_rate': "100.0 * SUM(CASE WHEN s.booking_status = 'Canceled' THEN f.booking_count ELSE 0 END) / NULLIF(SUM(f.booking_count),0)"}


def where_clause(filters):
    """Filter on booking date for a consistent booking cohort across both facts."""
    conditions = ['f.booking_date_key BETWEEN %s AND %s']
    values = [filters['start'], filters['end']]
    for name, column in FILTER_COLUMNS.items():
        if filters.get(name):
            conditions.append(column + ' = %s')
            values.append(filters[name])
    return 'WHERE ' + '\n  AND '.join(conditions), tuple(values)


def kpi_query(fact, filters):
    where, params = where_clause(filters)
    if fact == 'booking':
        return BOOKING_KPI + '\n' + BOOKING_FROM + '\n' + where, params
    return STAY_KPI + '\n' + STAY_FROM + '\n' + where, params


def group_query(fact, category, measure, filters):
    """Aggregate by one dimension, or by hotel name and city for property identity."""
    where, params = where_clause(filters)
    source = BOOKING_FROM if fact == 'booking' else STAY_FROM
    expression = MEASURES[measure]
    if category == 'Property':
        return (f'SELECT h.hotel_name AS hotel, h.city AS city, {expression} AS value\n'
                f'{source}\n{where}\nGROUP BY h.hotel_name, h.city\nORDER BY value DESC, hotel, city', params)
    column = CATEGORIES[category]
    order = 'category' if category in ('Lead time', 'Scheduled nights', 'Weekend nights') else 'value DESC, category'
    return (f'SELECT {column} AS category, {expression} AS value\n{source}\n{where}\n'
            f'GROUP BY {column}\nORDER BY {order}', params)


def monthly_query(fact, measure, filters, arrival=False):
    """Group by booking month, or scheduled arrival month within the same cohort."""
    source = BOOKING_FROM if fact == 'booking' else STAY_FROM
    date_alias = 'd'
    if arrival:
        source += '\nJOIN dim_date AS a ON f.scheduled_check_in_date_key = a.date_key'
        date_alias = 'a'
    where, params = where_clause(filters)
    return (f'SELECT {date_alias}.year AS year, {date_alias}.month_number AS month, {MEASURES[measure]} AS value\n'
            f'{source}\n{where}\nGROUP BY {date_alias}.year, {date_alias}.month_number\nORDER BY year, month', params)
