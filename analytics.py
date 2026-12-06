"""Simple calculations and display formatting; no Streamlit dependency."""
import pandas as pd


def ratio(numerator, denominator, multiplier=1):
    """Return None when a rate or average has no valid denominator."""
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
