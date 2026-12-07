# Shared Streamlit interface and four analytical page functions.
from datetime import datetime
from html import escape
import logging
import re

import pandas as pd
import plotly.express as px
import streamlit as st
from mysql.connector import Error
from database import WarehouseConfigurationError, run_query
from queries import DATE_RANGE, FILTER_OPTIONS, filter_options_query, kpi_query, group_query, monthly_query
from analytics import number, ratio, percent, month_labels

BLUE = '#305BD6'
INK = '#15233D'
MUTED = '#53637C'
GRID = '#E7EDF5'
STATUS_COLORS = {'Check-In': BLUE, 'Canceled': '#E17B63', 'No-Show': '#D9A13C'}
LOGGER = logging.getLogger(__name__)
MYSQL_ERROR_HINTS = {
    1044: 'Use a MySQL account with access to hotel_dw.',
    1045: 'Check the MySQL username and password in .streamlit/secrets.toml.',
    1049: 'Import source/hotel_dw.sql into a hotel_dw schema in MySQL Workbench.',
    1054: 'Check that the local warehouse columns match source/hotel_dw.sql.',
    1064: 'Check the SQL in queries.py for this part of the dashboard.',
    1142: 'Use a MySQL account with SELECT access to the warehouse tables.',
    1146: 'Check that all warehouse tables were imported into hotel_dw.',
    2002: 'Check that MySQL is running and that the host and port match MySQL Workbench.',
    2003: 'Check that MySQL is running and that the host and port match MySQL Workbench.',
    2005: 'Check the MySQL host in .streamlit/secrets.toml.',
    2013: 'Check the MySQL connection, then reload the dashboard.',
}


def query(sql, params=(), *, label='warehouse data'):
    # Run one dashboard query and report its purpose when it fails.
    try:
        return run_query(sql, params)
    except WarehouseConfigurationError as error:
        LOGGER.warning('Invalid MySQL configuration while loading %s', label)
        message = str(error)
    except Error as error:
        LOGGER.warning('MySQL query failed while loading %s (code %s)', label, error.errno)
        hint = MYSQL_ERROR_HINTS.get(
            error.errno, 'Check the MySQL connection and the warehouse import. See the README for debugging.'
        )
        message = f'MySQL error {error.errno}. {hint}' if error.errno else hint
    except (ValueError, OSError) as error:
        LOGGER.warning('Could not load %s (%s)', label, type(error).__name__)
        message = 'Check the local MySQL settings and the terminal output. See the README for debugging.'

    st.error(f'Could not load {label}. {message}')
    st.stop()


def reset_filters():
    for key in list(st.session_state):
        if key.startswith('filter_'):
            del st.session_state[key]


def filters():
    bounds = query(DATE_RANGE, label='the booking date range').iloc[0]
    if pd.isna(bounds.first_date) or pd.isna(bounds.last_date):
        st.info('No bookings exist in the warehouse.')
        st.stop()
    first = datetime.strptime(str(int(bounds.first_date)), '%Y%m%d').date()
    last = datetime.strptime(str(int(bounds.last_date)), '%Y%m%d').date()
    with st.sidebar:
        st.divider()
        st.markdown('#### Filters')
        dates = st.date_input('Booking date range', value=(first, last), min_value=first, max_value=last, key='filter_dates')
        filter_count = sum(st.session_state.get('filter_' + name) is not None for name in FILTER_OPTIONS)
        filter_label = f'More filters ({filter_count})' if filter_count else 'More filters'
        dimensions = {}
        with st.expander(filter_label):
            for name in FILTER_OPTIONS:
                option_rows = query(*filter_options_query(name), label=f'{name.lower()} filter options')
                options = option_rows['value'].tolist()
                dimensions[name] = st.selectbox(name, [None] + options, format_func=lambda value: 'All' if value is None else str(value), key='filter_' + name)
        st.button('Reset filters', icon=':material/filter_alt_off:', on_click=reset_filters)
        if st.button('Refresh data', icon=':material/refresh:'):
            run_query.clear()
            st.rerun()
    if len(dates) != 2 or dates[0] > dates[1]:
        st.info('Select a valid start and end date.')
        st.stop()
    return {'start': int(dates[0].strftime('%Y%m%d')), 'end': int(dates[1].strftime('%Y%m%d')), **dimensions}


def page_header(title, description):
    selected = st.session_state['selected_filters']
    start = datetime.strptime(str(selected['start']), '%Y%m%d')
    end = datetime.strptime(str(selected['end']), '%Y%m%d')
    st.html(f'''
        <header class="dashboard-topbar">
            <div class="dashboard-topbar__heading">
                <h1>{escape(title)}</h1>
                <p>{escape(description)}</p>
            </div>
            <div class="dashboard-period">
                <span class="dashboard-period__label">Booking period</span>
                <time datetime="{start:%Y-%m-%d}">{start:%b %d, %Y}</time>
                &ndash;
                <time datetime="{end:%Y-%m-%d}">{end:%b %d, %Y}</time>
            </div>
        </header>
    ''')
    return selected


def kpis(items):
    with st.container(key='kpi-grid'):
        columns = st.columns(len(items), gap='small')
        for index, (column, (label, value, note)) in enumerate(zip(columns, items)):
            with column:
                with st.container(border=True, key=f'kpi-card-{index}'):
                    st.metric(label, value, help=note)


def figure(data, title, kind='bar', unit='Count'):
    key = re.sub(r'[^a-z0-9]+', '-', title.lower()).strip('-')
    with st.container(border=True, key=f'chart-card-{key}'):
        st.markdown('### ' + title)
        if data.empty:
            st.info('No matching records.')
            return
        data = data.copy()
        data['value'] = pd.to_numeric(data['value'])
        value_format = ',.2f' if unit in ('Percent', 'Reported amount') else ',.0f'
        suffix = '%' if unit == 'Percent' else ''
        if kind == 'line':
            data = month_labels(data)
            fig = px.line(data, x='month_label', y='value', markers=True, labels={'month_label': 'Month', 'value': unit})
            fig.update_traces(
                line=dict(color=BLUE, width=2.6),
                marker=dict(size=5, color=BLUE),
                fill='tozeroy', fillcolor='rgba(48,91,214,.09)',
                hovertemplate=f'%{{x|%B %Y}}<br>{unit}: %{{y:{value_format}}}<extra></extra>',
            )
            fig.update_xaxes(tickformat='%b %y', nticks=7)
            fig.update_yaxes(rangemode='tozero')
        elif kind == 'donut':
            fig = px.pie(data, names='category', values='value', hole=.70, color='category', color_discrete_map=STATUS_COLORS)
            fig.update_traces(
                textinfo='none', marker_line=dict(color='#FFFFFF', width=3),
                hovertemplate='%{label}<br>%{value:,.0f} (%{percent})<extra></extra>',
            )
            fig.add_annotation(
                x=.5, y=.5, xref='paper', yref='paper', showarrow=False,
                text=f'<b>{number(data["value"].sum())}</b><br><span style="font-size:12px">{unit}</span>',
                font=dict(size=22, color=INK),
            )
        elif kind == 'distribution':
            axis = 'Days' if 'Lead time' in title else 'Nights'
            fig = px.bar(data, x='category', y='value', labels={'category': axis, 'value': unit}, color_discrete_sequence=[BLUE])
            fig.update_traces(hovertemplate=f'%{{x}} {axis.lower()}<br>{unit}: %{{y:{value_format}}}<extra></extra>')
        else:
            if 'hotel' in data:
                data = data.head(10).copy()
                data['category'] = data['hotel'] + ' — ' + data['city']
            fig = px.bar(data, x='value', y='category', orientation='h', labels={'category': '', 'value': unit}, color_discrete_sequence=[BLUE])
            fig.update_traces(hovertemplate=f'%{{y}}<br>{unit}: %{{x:{value_format}}}{suffix}<extra></extra>')
            fig.update_xaxes(showgrid=True, ticksuffix=suffix)
            fig.update_yaxes(autorange='reversed', showgrid=False)
        fig.update_layout(
            height=max(285, len(data) * 35 + 55) if kind == 'bar' else 285,
            margin=dict(l=8, r=14, t=12, b=10),
            paper_bgcolor='rgba(0,0,0,0)', plot_bgcolor='rgba(0,0,0,0)',
            font=dict(family='Arial, sans-serif', color=MUTED, size=12),
            hoverlabel=dict(bgcolor=INK, font_color='white', bordercolor=INK),
            legend=dict(orientation='h', x=.5, xanchor='center', y=-.06, yanchor='top'),
            legend_title_text='', bargap=.37,
        )
        if kind != 'donut':
            fig.update_xaxes(automargin=True, gridcolor=GRID, zeroline=False, title_standoff=10)
            fig.update_yaxes(automargin=True, gridcolor=GRID, zeroline=False, title_standoff=10)
        st.plotly_chart(fig, theme=None, config={'displayModeBar': False})


def group(fact, category, measure, selected):
    return query(*group_query(fact, category, measure, selected), label=f'{measure} by {category.lower()}')


def monthly(fact, measure, selected, arrival=False):
    date_role = 'scheduled arrival month' if arrival else 'booking month'
    return query(*monthly_query(fact, measure, selected, arrival), label=f'{measure} by {date_role}')


def chart_pair(left, right, *, widths=(1, 1)):
    with st.container(key='chart-row-' + re.sub(r'[^a-z0-9]+', '-', left[1].lower()).strip('-')):
        for column, args in zip(st.columns(widths, gap='small'), (left, right)):
            with column:
                figure(*args)


def download_table(frame, name, title, category_label='Category', value_label='Count'):
    with st.container(key='detail-card', border=True):
        st.markdown('## ' + title)
        st.dataframe(
            frame, hide_index=True,
            column_config={'hotel': 'Hotel', 'city': 'City', 'category': category_label, 'value': value_label},
        )
        st.download_button('Download CSV', frame.to_csv(index=False), file_name=name + '.csv', mime='text/csv', icon=':material/download:')


def show_overview():
    selected = page_header(
        'Performance overview',
        'Bookings, recorded stays, and reported revenue across your hotel portfolio.',
    )
    bookings = query(*kpi_query('booking', selected), label='booking KPIs').iloc[0]
    stays = query(*kpi_query('stay', selected), label='stay KPIs').iloc[0]
    average_nights = ratio(stays.nights, stays.stays)
    kpis([
        ('Total bookings', number(bookings.bookings), 'All booking statuses'),
        ('Recorded stays', number(stays.stays), 'Recorded check-ins'),
        ('Reported revenue', number(bookings.revenue), 'Currency unspecified'),
        ('Cancellation rate', percent(bookings.canceled, bookings.bookings), 'Canceled / all bookings'),
        ('Recorded guests', number(stays.guests), 'Guest counts, not unique people'),
        ('Avg. scheduled stay', number(average_nights, 2), 'Nights per recorded stay'),
    ])
    chart_pair(
        (monthly('booking', 'bookings', selected), 'Booking trends', 'line', 'Bookings'),
        (group('booking', 'Status', 'bookings', selected), 'Booking outcomes', 'donut', 'Bookings'),
        widths=(2, 1),
    )
    chart_pair(
        (monthly('booking', 'revenue', selected), 'Reported revenue by month', 'line', 'Reported amount'),
        (group('booking', 'Channel', 'bookings', selected), 'Bookings by channel', 'bar', 'Bookings'),
        widths=(2, 1),
    )

    # Combine property totals after each measure has been grouped at the same grain.
    property_columns = ['hotel', 'city']
    bookings_by_property = group('booking', 'Property', 'bookings', selected).rename(columns={'value': 'Bookings'})
    revenue_by_property = group('booking', 'Property', 'revenue', selected).rename(columns={'value': 'Reported revenue'})
    stays_by_property = group('stay', 'Property', 'stays', selected).rename(columns={'value': 'Recorded stays'})
    summary = bookings_by_property.merge(revenue_by_property, on=property_columns, how='left')
    summary = summary.merge(stays_by_property, on=property_columns, how='left')
    summary = summary.fillna({'Recorded stays': 0})
    download_table(summary, 'hotel_performance', 'Hotel performance')


def show_booking():
    selected = page_header('Booking analytics', 'Track reservation demand, outcomes, and channel performance.')
    bookings = query(*kpi_query('booking', selected), label='booking KPIs').iloc[0]

    # All three outcome rates use the same total-booking denominator.
    total = bookings.bookings
    kpis([
        ('Total bookings', number(total), 'All statuses'),
        ('Check-in rate', percent(bookings.check_in, total), 'Check-in / all bookings'),
        ('Cancellation rate', percent(bookings.canceled, total), 'Canceled / all bookings'),
        ('No-show rate', percent(bookings.no_show, total), 'No-show / all bookings'),
        ('Average lead time', number(bookings.lead_time, 2), 'Days before scheduled arrival'),
    ])
    chart_pair(
        (monthly('booking', 'bookings', selected), 'Monthly booking volume', 'line', 'Bookings'),
        (group('booking', 'Status', 'bookings', selected), 'Booking outcomes', 'donut', 'Bookings'),
        widths=(2, 1),
    )
    chart_pair(
        (group('booking', 'Channel', 'bookings', selected), 'Bookings by channel', 'bar', 'Bookings'),
        (group('booking', 'Channel', 'cancellation_rate', selected), 'Cancellation rate by channel', 'bar', 'Percent'),
    )
    chart_pair(
        (group('booking', 'Hotel type', 'bookings', selected), 'Bookings by hotel type', 'bar', 'Bookings'),
        (group('booking', 'City', 'bookings', selected), 'Bookings by city', 'bar', 'Bookings'),
    )
    chart_pair(
        (group('booking', 'Customer type', 'bookings', selected), 'Customer segments', 'bar', 'Bookings'),
        (group('booking', 'Payment', 'bookings', selected), 'Payment methods', 'bar', 'Bookings'),
    )
    figure(group('booking', 'Lead time', 'bookings', selected), 'Lead time distribution', 'distribution', 'Bookings')
    status_counts = group('booking', 'Status', 'bookings', selected)
    download_table(status_counts, 'booking_status', 'Booking status detail', 'Status')


def show_stay():
    selected = page_header('Stay analytics', 'Explore recorded check-ins, guest counts, and scheduled room nights.')
    stays = query(*kpi_query('stay', selected), label='stay KPIs').iloc[0]
    average_nights = ratio(stays.nights, stays.stays)
    kpis([
        ('Recorded stays', number(stays.stays), 'Check-in records'),
        ('Recorded guests', number(stays.guests), 'Not unique people'),
        ('Avg. scheduled stay', number(average_nights, 2), 'Nights per recorded stay'),
        ('Booked rooms', number(stays.rooms), 'Room reservations'),
        ('Scheduled room nights', number(stays.room_nights), 'Rooms x scheduled nights'),
        ('Scheduled weekend nights', number(stays.weekend_nights), 'Sum of source weekend nights'),
    ])
    chart_pair(
        (monthly('stay', 'stays', selected, arrival=True), 'Recorded stays by scheduled arrival', 'line', 'Recorded stays'),
        (group('stay', 'Room type', 'stays', selected), 'Stays by room type', 'bar', 'Recorded stays'),
        widths=(2, 1),
    )
    guest_data = pd.DataFrame(columns=['category', 'value'])
    if stays.stays:
        guest_data = pd.DataFrame({
            'category': ['Adults', 'Children'],
            'value': [stays.adults, stays.children],
        })
    chart_pair(
        (guest_data, 'Recorded guest composition', 'bar', 'Guests'),
        (group('stay', 'Meal plan', 'stays', selected), 'Meal plans', 'bar', 'Recorded stays'),
    )
    chart_pair(
        (group('stay', 'Scheduled nights', 'stays', selected), 'Scheduled stay duration', 'distribution', 'Recorded stays'),
        (group('stay', 'Weekend nights', 'stays', selected), 'Weekend nights distribution', 'distribution', 'Recorded stays'),
    )
    figure(group('stay', 'City', 'stays', selected), 'Stays by city', 'bar', 'Recorded stays')
    room_type_counts = group('stay', 'Room type', 'stays', selected)
    download_table(room_type_counts, 'stay_room_type', 'Stay detail by room type', 'Room type')


def show_revenue():
    selected = page_header('Revenue analytics', 'Source-reported amounts with currency and collection status unspecified.')
    bookings = query(*kpi_query('booking', selected), label='revenue KPIs').iloc[0]
    average_per_booking = ratio(bookings.revenue, bookings.bookings)
    average_per_check_in = ratio(bookings.check_in_revenue, bookings.check_in)
    kpis([
        ('Reported revenue', number(bookings.revenue), 'All statuses'),
        ('Check-in associated revenue', number(bookings.check_in_revenue), 'Check-in status only'),
        ('Avg. revenue per booking', number(average_per_booking, 2), 'Reported amount / bookings'),
        ('Avg. revenue per check-in', number(average_per_check_in, 2), 'Check-in amount / check-ins'),
    ])
    figure(monthly('booking', 'revenue', selected), 'Reported revenue by booking month', 'line', 'Reported amount')
    chart_pair(
        (group('booking', 'Hotel type', 'revenue', selected), 'Reported revenue by hotel type', 'bar', 'Reported amount'),
        (group('booking', 'City', 'revenue', selected), 'Reported revenue by city', 'bar', 'Reported amount'),
    )
    chart_pair(
        (group('booking', 'Room type', 'revenue', selected), 'Reported revenue by room type', 'bar', 'Reported amount'),
        (group('booking', 'Channel', 'revenue', selected), 'Reported revenue by channel', 'bar', 'Reported amount'),
    )
    property_revenue = group('booking', 'Property', 'revenue', selected)
    chart_pair(
        (group('booking', 'Status', 'revenue', selected), 'Reported revenue by booking status', 'bar', 'Reported amount'),
        (property_revenue, 'Top 10 hotel properties', 'bar', 'Reported amount'),
    )
    download_table(property_revenue, 'property_revenue', 'Property revenue ranking', value_label='Reported revenue')
