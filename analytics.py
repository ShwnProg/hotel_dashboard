# Simple calculations and display formatting; no Streamlit dependency.
import pandas as pd

BOOKING_OUTCOMES = {'check_in': 'Check-In', 'canceled': 'Canceled', 'no_show': 'No-Show'}


def ratio(numerator, denominator, multiplier=1):
    # Return None when a rate or average has no valid denominator.
    if not denominator:
        return None
    return float(numerator) / float(denominator) * multiplier


def number(value, decimals=0):
    if value is None or pd.isna(value):
        return 'N/A'
    return f'{value:,.{decimals}f}'


def percent(numerator, denominator):
    value = ratio(numerator, denominator, 100)
    return 'N/A' if value is None else number(value, 2) + '%'


def month_labels(frame):
    result = frame.copy()
    if not result.empty:
        result['month_label'] = pd.to_datetime(dict(year=result.year, month=result.month, day=1))
    return result


def rates(numerator, denominator):
    numerator = pd.to_numeric(numerator)
    denominator = pd.to_numeric(denominator)
    return 100 * numerator.div(denominator.where(denominator > 0))


def booking_outcome_shares(frame):
    # Keep all status counts alongside each percentage for the chart tooltip.
    result = pd.concat([
        frame.assign(
            status=label, outcome_count=pd.to_numeric(frame[column]),
            share=rates(frame[column], frame['bookings']),
        )
        for column, label in BOOKING_OUTCOMES.items()
    ], ignore_index=True)
    return result.dropna(subset=['share'])


def meal_plan_shares(frame):
    result = frame.copy()
    result['stays'] = pd.to_numeric(result['stays'])
    result['total_stays'] = result.groupby('category')['stays'].transform('sum')
    result['share'] = rates(result['stays'], result['total_stays'])
    return result.dropna(subset=['share'])


def property_summary(bookings, stays):
    summary = bookings.merge(stays, on='hotel_key', how='left', validate='one_to_one')
    summary['stays'] = pd.to_numeric(summary['stays']).fillna(0).astype(int)
    summary['check_in_rate'] = rates(summary['check_in'], summary['bookings'])
    summary['cancellation_rate'] = rates(summary['canceled'], summary['bookings'])
    denominator = pd.to_numeric(summary['bookings'])
    summary['avg_revenue'] = pd.to_numeric(summary['revenue']).div(denominator.where(denominator > 0))
    return summary
