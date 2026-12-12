# Shared Streamlit interface and four analytical page functions.
from datetime import datetime
from html import escape
import logging
import re
from textwrap import wrap

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st
from mysql.connector import Error
from database import WarehouseConfigurationError, run_query
from queries import (
    DATE_RANGE, FILTER_OPTIONS, booking_outcomes_query, filter_options_query,
    group_query, kpi_query, monthly_query, property_performance_queries,
    revenue_by_stay_length_query, revenue_performance_query, stay_relationship_query,
)
from analytics import (
    BOOKING_OUTCOMES, booking_outcome_shares, meal_plan_shares,
    period_totals, number, percent, property_summary, rates, ratio,
)

BLUE = '#305BD6'
INK = '#15233D'
MUTED = '#53637C'
GRID = '#E7EDF5'
CHART_HEIGHT = 300
STATUS_COLORS = {'Check-In': BLUE, 'Canceled': '#E17B63', 'No-Show': '#D9A13C'}
MEAL_COLORS = {
    'Breakfast Included': BLUE, 'Full Board': '#538D84',
    'Half Board': '#D9A13C', 'No Meal': '#7D6CAD',
}
LEAD_TIME_LABELS = {1: '0–7 days', 2: '8–30 days', 3: '31–60 days', 4: '61+ days'}
STAY_LENGTH_LABELS = {1: '0–1 nights', 2: '2–3 nights', 3: '4–7 nights', 4: '8+ nights'}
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


def filters(booking=False):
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
        st.selectbox('Group dates by', ['Monthly', 'Quarterly', 'Yearly'], key='filter_period')
        filter_count = sum(bool(st.session_state.get('filter_' + name)) for name in FILTER_OPTIONS)
        filter_label = f'More filters ({filter_count})' if filter_count else 'More filters'
        dimensions = {}
        if booking:
            dimensions['Status'] = st.selectbox(
                'Booking status', [None, *STATUS_COLORS], key='filter_status',
                format_func=lambda x: x or 'All statuses',
            )
        with st.expander(filter_label):
            for name in FILTER_OPTIONS:
                option_rows = query(*filter_options_query(name), label=f'{name.lower()} filter options')
                options = option_rows['value'].tolist()
                if name in ('City', 'Room type'):
                    dimensions[name] = st.multiselect(name, options, placeholder='All', key='filter_' + name)
                else:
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


def chart_card(title):
    key = re.sub(r'[^a-z0-9]+', '-', title.lower()).strip('-')
    return st.container(border=True, key=f'chart-card-{key}')


def display_chart(fig, height=CHART_HEIGHT, *, donut=False, zoom=False):
    # Keep legends clear of axis labels and reserve space for wrapped entries.
    has_legend = donut or len(fig.data) > 1
    fig.update_layout(
        height=height, margin=dict(l=8, r=16, t=12, b=54 if has_legend else 16),
        paper_bgcolor='rgba(0,0,0,0)', plot_bgcolor='rgba(0,0,0,0)',
        font=dict(family='Arial, sans-serif', color=MUTED, size=13),
        hoverlabel=dict(bgcolor=INK, font_color='white', bordercolor=INK),
        legend=dict(orientation='h', x=.5, xanchor='center', y=0, yanchor='bottom', yref='container'),
        legend_title_text='', bargap=.37,
    )
    if not donut:
        fig.update_xaxes(automargin=True, gridcolor=GRID, zeroline=False, title_standoff=10)
        fig.update_yaxes(automargin=True, gridcolor=GRID, zeroline=False, title_standoff=10)
    st.plotly_chart(
        fig, theme=None, width='stretch',
        config={'displayModeBar': zoom, 'displaylogo': False,
                'modeBarButtonsToRemove': ['lasso2d', 'select2d', 'toImage']},
    )


def bar_chart_height(categories):
    return max(CHART_HEIGHT, 28 * categories + 96)


def wrap_category_ticks(fig, categories):
    labels = categories.drop_duplicates().tolist()
    fig.update_yaxes(
        tickmode='array', tickvals=labels,
        ticktext=['<br>'.join(wrap(str(label), width=19, break_long_words=False)) for label in labels],
    )


def no_records(data):
    if data.empty:
        st.info('No matching records.')
    return data.empty


def figure(data, title, kind='bar', unit='Count'):
    with chart_card(title):
        st.markdown('### ' + title)
        if no_records(data):
            return
        data = data.copy()
        data['value'] = pd.to_numeric(data['value'])
        value_format = ',.2f' if unit in ('Percent', 'Reported amount', 'Avg. scheduled nights') else ',.0f'
        suffix = '%' if unit == 'Percent' else ''
        if kind == 'line':
            grouping = st.session_state.filter_period
            bounds = None if 'arrival' in title else st.session_state.selected_filters
            totals = period_totals(data, grouping, ['value'], bounds)
            labels = totals.index.tolist()
            if len(labels) == 1:
                fig = go.Figure(go.Bar(x=labels, y=totals.value, marker_color=BLUE,
                                       texttemplate='%{y:,.0f}', textposition='inside'))
            else:
                fig = go.Figure(go.Scatter(x=labels, y=totals.value, mode='lines+markers',
                                          line=dict(color=BLUE, width=2.6), fill='tozeroy',
                                          fillcolor='rgba(48,91,214,.09)'))
            fig.update_traces(hovertemplate=f'%{{x}}<br>{unit}: %{{y:{value_format}}}<extra></extra>')
            fig.update_xaxes(type='category', tickvals=labels[::max(1, (len(labels)+6)//7)])
            fig.update_yaxes(rangemode='tozero', title=unit)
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
        else:
            fig = px.bar(data, x='value', y='category', orientation='h', labels={'category': '', 'value': unit}, color_discrete_sequence=[BLUE])
            fig.update_traces(hovertemplate=f'%{{y}}<br>{unit}: %{{x:{value_format}}}{suffix}<extra></extra>')
            fig.update_xaxes(showgrid=True, ticksuffix=suffix)
            fig.update_yaxes(autorange='reversed', showgrid=False)
            wrap_category_ticks(fig, data['category'])
        height = bar_chart_height(len(data)) if kind == 'bar' else CHART_HEIGHT
        display_chart(fig, height, donut=kind == 'donut')


def group(fact, category, measure, selected):
    return query(*group_query(fact, category, measure, selected), label=f'{measure} by {category.lower()}')


def monthly(fact, measure, selected, arrival=False):
    date_role = 'scheduled arrival month' if arrival else 'booking month'
    return query(*monthly_query(fact, measure, selected, arrival), label=f'{measure} by {date_role}')


def chart_columns(key, widths=(1, 1)):
    with st.container(key='chart-row-' + key):
        return st.columns(widths, gap='small')


def chart_pair(left, right, *, widths=(1, 1)):
    key = re.sub(r'[^a-z0-9]+', '-', left[1].lower()).strip('-')
    for column, args in zip(chart_columns(key, widths), (left, right)):
        with column:
            figure(*args)


def download_table(frame, name, title, category_label='Category', value_label='Count', *, columns=None):
    with st.container(key='detail-card', border=True):
        st.markdown('## ' + title)
        st.dataframe(
            frame, hide_index=True, width='stretch',
            column_config={
                'hotel': st.column_config.TextColumn('Hotel', width='medium'),
                'city': 'City', 'category': category_label, 'value': value_label,
                **(columns or {}),
            },
        )
        st.download_button('Download CSV', frame.to_csv(index=False), file_name=name + '.csv', mime='text/csv', icon=':material/download:')


def monthly_outcomes(data, selected):
    title = st.session_state.filter_period + ' bookings and outcomes'
    with chart_card(title):
        st.markdown('### ' + title)
        if no_records(data):
            return
        columns = {'bookings': 'Total bookings', 'check_in': 'Check-In', 'canceled': 'Canceled', 'no_show': 'No-Show'}
        totals = period_totals(data, st.session_state.filter_period, list(columns), selected)
        fig = go.Figure()
        for column, label in columns.items():
            color = STATUS_COLORS.get(label, INK)
            if len(totals) == 1:
                fig.add_bar(x=totals.index, y=totals[column], name=label, marker_color=color,
                            texttemplate='%{y:,.0f}', textposition='outside', cliponaxis=False)
            else:
                fig.add_scatter(x=totals.index, y=totals[column], name=label, mode='lines+markers',
                                line={'color': color, 'width': 2.4}, hovertemplate='%{y:,.0f}')
        fig.update_layout(hovermode='x unified', yaxis_title='Bookings')
        fig.update_xaxes(type='category', tickvals=totals.index[::max(1, (len(totals)+5)//6)].tolist())
        if len(totals) == 1:
            fig.update_yaxes(range=[0, totals.bookings.max() * 1.25])
        fig.update_yaxes(rangemode='tozero')
        display_chart(fig)


def lead_time_chart(data):
    title = 'Cancellation rate by lead time'
    with chart_card(title):
        st.markdown('### ' + title)
        if no_records(data):
            return
        data = data.assign(
            category=data['category'].map(LEAD_TIME_LABELS),
            rate=rates(data['canceled'], data['bookings']),
        )
        fig = px.bar(
            data, x='rate', y='category', orientation='h', custom_data=['bookings', 'canceled'],
            labels={'category': '', 'rate': 'Cancellation rate (%)'}, color_discrete_sequence=[BLUE],
            category_orders={'category': list(LEAD_TIME_LABELS.values())},
        )
        fig.update_yaxes(autorange='reversed')
        fig.update_xaxes(range=[0, 100], ticksuffix='%')
        fig.update_traces(hovertemplate=(
            '%{y}<br>Cancellation rate: %{x:.2f}%<br>Total bookings: %{customdata[0]:,.0f}'
            '<br>Canceled: %{customdata[1]:,.0f}<extra></extra>'
        ))
        display_chart(fig)


def stacked_chart(data, series, colors, custom_data, hover, *, volume=False):
    measure, axis_title = ('outcome_count', 'Bookings') if volume else ('share', 'Share (%)')
    fig = px.bar(
        data, x=measure, y='category', color=series, orientation='h', custom_data=custom_data,
        color_discrete_map=colors, labels={measure: axis_title, 'category': '', series: ''},
        category_orders={'category': data['category'].unique().tolist(), series: list(colors)},
    )
    fig.update_yaxes(autorange='reversed')
    wrap_category_ticks(fig, data['category'])
    if not volume:
        fig.update_xaxes(range=[0, 100], ticksuffix='%')
    fig.update_traces(hovertemplate=hover)
    display_chart(fig, height=bar_chart_height(data['category'].nunique()))


def booking_mix(data, title, *, volume=False):
    with chart_card(title):
        st.markdown('### ' + title)
        shares = booking_outcome_shares(data)
        if no_records(shares):
            return
        value = '%{x:,.0f} (%{customdata[5]:.2f}%)' if volume else '%{x:.2f}%'
        stacked_chart(
            shares, 'status', STATUS_COLORS, ['status', 'bookings', *BOOKING_OUTCOMES, 'share'],
            '%{y}<br>%{customdata[0]}: ' + value + '<br>Total bookings: %{customdata[1]:,.0f}'
            '<br>Check-ins: %{customdata[2]:,.0f}<br>Canceled: %{customdata[3]:,.0f}'
            '<br>No-shows: %{customdata[4]:,.0f}<extra></extra>',
            volume=volume,
        )


def meal_plan_mix(data):
    title = 'Meal plan mix by customer type'
    with chart_card(title):
        st.markdown('### ' + title)
        shares = meal_plan_shares(data)
        if no_records(shares):
            return
        stacked_chart(
            shares, 'meal_plan', MEAL_COLORS, ['meal_plan', 'stays', 'total_stays'],
            '%{y}<br>%{customdata[0]}: %{x:.2f}%'
            '<br>Stays on plan: %{customdata[1]:,.0f}<br>Segment stays: %{customdata[2]:,.0f}<extra></extra>',
        )


def metric_chart(data, title, key, metrics, context=()):
    # Map each selector choice to a SQL/result column and a display format.
    with chart_card(title):
        st.markdown('### ' + title)
        label = st.selectbox('Measure', list(metrics), key=key)
        column, decimals, suffix = metrics[label]
        data = data.assign(value=pd.to_numeric(data[column])).sort_values(
            ['value', 'category'], ascending=[False, True],
        )
        if no_records(data):
            return
        if not data['value'].notna().any():
            st.info('This measure is unavailable for the selected records.')
            return

        # N/A stays distinct from a measured zero for categories with no denominator.
        unavailable = data.loc[data['value'].isna(), 'category'].tolist()
        data = data.dropna(subset=['value']).copy()
        context = [(field, detail) for field, detail in context if field != column]
        details = [field for field, _ in context]
        fig = px.bar(
            data, x='value', y='category', orientation='h', custom_data=details,
            labels={'category': '', 'value': label}, color_discrete_sequence=[BLUE],
        )
        hover = f'%{{y}}<br>{label}: %{{x:,.{decimals}f}}{suffix}'
        for index, (_, detail) in enumerate(context):
            hover += f'<br>{detail}: %{{customdata[{index}]:,.0f}}'
        fig.update_traces(hovertemplate=hover + '<extra></extra>')
        fig.update_yaxes(autorange='reversed')
        wrap_category_ticks(fig, data['category'])
        if suffix == '%':
            fig.update_xaxes(range=[0, 100], ticksuffix='%')
        display_chart(fig, height=bar_chart_height(len(data)))
        if unavailable:
            st.caption('Unavailable for ' + ', '.join(unavailable))


def guest_duration_chart(data):
    title = 'Average Scheduled Nights by Guest Count'
    with chart_card(title):
        st.markdown('### ' + title)
        if no_records(data):
            return
        data = data.sort_values('guests').assign(
            guest_count=lambda rows: rows['guests'].astype(str),
            avg_nights=lambda rows: pd.to_numeric(rows['avg_nights']),
            stays=lambda rows: rows['stays'].astype(int),
        )
        data['annotation'] = [
            f'{average:.2f}<br>{count:,} {"stay" if count == 1 else "stays"}'
            for average, count in zip(data['avg_nights'], data['stays'])
        ]
        fig = px.bar(
            data, x='avg_nights', y='guest_count', orientation='h',
            text='annotation', custom_data=['stays'],
            labels={'guest_count': 'Guests per stay', 'avg_nights': 'Average scheduled nights'},
            color_discrete_sequence=[BLUE],
        )
        fig.update_traces(textposition='outside', cliponaxis=False, hovertemplate=(
            'Guests per stay: %{y}<br>Average scheduled nights: %{x:.2f}'
            '<br>Recorded stays: %{customdata[0]:,.0f}<extra></extra>'
        ))
        fig.update_xaxes(range=[0, max(1, data['avg_nights'].max() * 1.75)])
        fig.update_yaxes(type='category', autorange='reversed')
        display_chart(fig, height=bar_chart_height(len(data)))


def revenue_by_stay_length_chart(data):
    title = 'Average Reported Revenue per Check-in by Stay Length'
    with chart_card(title):
        st.markdown('### ' + title)
        if no_records(data):
            return
        data = data.assign(
            stay_length=data['stay_length'].map(STAY_LENGTH_LABELS),
            avg_revenue=pd.to_numeric(data['avg_revenue']),
        )
        data['annotation'] = [
            f'{number(average)}<br>{number(count)} check-ins'
            for average, count in zip(data['avg_revenue'], data['check_ins'])
        ]
        fig = px.bar(
            data, x='avg_revenue', y='stay_length', orientation='h',
            text='annotation', custom_data=['check_ins', 'revenue'],
            labels={'stay_length': 'Scheduled nights', 'avg_revenue': 'Average reported revenue'},
            color_discrete_sequence=[BLUE],
        )
        fig.update_traces(textposition='outside', cliponaxis=False, hovertemplate=(
            '%{y}<br>Average reported revenue: %{x:,.2f}'
            '<br>Check-in bookings: %{customdata[0]:,.0f}'
            '<br>Total reported revenue: %{customdata[1]:,.2f}<extra></extra>'
        ))
        fig.update_yaxes(autorange='reversed')
        fig.update_xaxes(range=[min(0, data['avg_revenue'].min() * 2), max(1, data['avg_revenue'].max() * 2)])
        display_chart(fig)


def hotel_performance(selected):
    booking_query, stay_query = property_performance_queries(selected)
    bookings = query(*booking_query, label='property bookings and revenue')
    stays = query(*stay_query, label='property recorded stays')
    return property_summary(bookings, stays)


def property_revenue_chart(data):
    title = 'Booking volume vs. reported revenue by hotel'
    with chart_card(title):
        st.markdown('### ' + title)
        if no_records(data):
            return
        fig = px.scatter(
            data, x='bookings', y='revenue', hover_name='hotel', custom_data=['city', 'stays', 'avg_revenue'],
            labels={'bookings': 'Total bookings', 'revenue': 'Reported revenue'}, color_discrete_sequence=[BLUE],
        )
        fig.update_traces(marker=dict(size=8, opacity=.72), hovertemplate=(
            '<b>%{hovertext}</b><br>%{customdata[0]}<br>Bookings: %{x:,.0f}'
            '<br>Reported revenue: %{y:,.2f}<br>Recorded stays: %{customdata[1]:,.0f}'
            '<br>Avg. revenue per booking: %{customdata[2]:,.2f}<extra></extra>'
        ))
        display_chart(fig, zoom=True)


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
    left, right = chart_columns('monthly-booking-outcomes', (3, 2))
    with left:
        monthly_outcomes(query(*booking_outcomes_query('Month', selected), label='monthly booking outcomes'), selected)
    with right:
        figure(group('booking', 'Status', 'bookings', selected), 'Booking outcomes', 'donut', 'Bookings')
    left, right = chart_columns('revenue-and-channel-outcomes')
    with left:
        figure(monthly('booking', 'revenue', selected), st.session_state.filter_period + ' reported revenue by booking date', 'line', 'Reported amount')
    with right:
        booking_mix(
            query(*booking_outcomes_query('Channel', selected), label='channel outcomes'),
            'Booking volume and outcomes by channel', volume=True,
        )

    summary = hotel_performance(selected)[[
        'hotel', 'city', 'bookings', 'stays', 'check_in_rate', 'cancellation_rate', 'revenue', 'avg_revenue',
    ]].rename(columns={
        'bookings': 'Bookings', 'stays': 'Recorded stays', 'check_in_rate': 'Check-in rate',
        'cancellation_rate': 'Cancellation rate', 'revenue': 'Reported revenue',
        'avg_revenue': 'Avg. revenue per booking',
    })
    download_table(summary, 'hotel_performance', 'Hotel performance', columns={
        'Check-in rate': st.column_config.NumberColumn(format='%.2f%%'),
        'Cancellation rate': st.column_config.NumberColumn(format='%.2f%%'),
        'Avg. revenue per booking': st.column_config.NumberColumn(format='localized', step=.01),
    })


def show_booking():
    selected = page_header('Booking analytics', 'Track reservation demand, outcomes, and channel performance.')
    bookings = query(*kpi_query('booking', selected), label='booking KPIs').iloc[0]

    total = bookings.bookings
    status = selected.get('Status')
    if status:
        # Compare the slice with all outcomes under the same dates and dimensions.
        base = query(*kpi_query('booking', {**selected, 'Status': None})).iloc[0]
        kpis([
            (status + ' bookings', number(total), 'Selected status'),
            ('Share of bookings', percent(total, base.bookings), 'Selected status / all matching bookings'),
            ('All bookings', number(base.bookings), 'Same filters, all statuses'),
            ('Average lead time', number(bookings.lead_time, 2), 'Days before scheduled arrival'),
        ])
    else:
        kpis([
            ('Total bookings', number(total), 'All statuses'),
            ('Check-in rate', percent(bookings.check_in, total), 'Check-in / all bookings'),
            ('Cancellation rate', percent(bookings.canceled, total), 'Canceled / all bookings'),
            ('No-show rate', percent(bookings.no_show, total), 'No-show / all bookings'),
            ('Average lead time', number(bookings.lead_time, 2), 'Days before scheduled arrival'),
        ])
    status_counts = group('booking', 'Status', 'bookings', selected)
    trend = (monthly('booking', 'bookings', selected), st.session_state.filter_period + ' booking volume', 'line', 'Bookings')
    if status:
        chart_pair(trend, (group('booking', 'Customer type', 'bookings', selected), 'Bookings by customer type', 'bar', 'Bookings'))
    else:
        chart_pair(trend, (status_counts, 'Booking outcomes', 'donut', 'Bookings'), widths=(3, 2))
        left, right = chart_columns('cancellations-and-customer-outcomes')
        with left:
            lead_time_chart(query(*booking_outcomes_query('Lead time', selected), label='lead time outcomes'))
        with right:
            booking_mix(query(*booking_outcomes_query('Customer type', selected), label='customer type outcomes'),
                        'Booking outcomes by customer type')
    channels = query(*booking_outcomes_query('Channel', selected), label='channel outcomes')
    if status:
        figure(channels.rename(columns={'bookings': 'value'}), 'Bookings by channel', 'bar', 'Bookings')
    else:
        for column in BOOKING_OUTCOMES:
            channels[column + '_rate'] = rates(channels[column], channels['bookings'])
        metric_chart(channels, 'Booking performance by channel', 'booking_channel_metric', {
            'Booking volume': ('bookings', 0, ''),
            'Check-in rate': ('check_in_rate', 2, '%'),
            'Cancellation rate': ('canceled_rate', 2, '%'),
            'No-show rate': ('no_show_rate', 2, '%'),
        }, [('bookings', 'Total bookings'), ('check_in', 'Check-ins'), ('canceled', 'Canceled'), ('no_show', 'No-shows')])
    chart_pair(
        (group('booking', 'Hotel type', 'bookings', selected), 'Bookings by hotel type', 'bar', 'Bookings'),
        (group('booking', 'Payment', 'bookings', selected), 'Payment methods', 'bar', 'Bookings'),
    )
    figure(group('booking', 'City', 'bookings', selected), 'Bookings by city', 'bar', 'Bookings')
    views = ['City and room type'] if status else ['Channel and status', 'City and room type', 'Status']
    view = st.selectbox('Booking detail', views, key='filter_detail') if not status else views[0]
    if view == 'City and room type':
        rows = group('booking', 'City and room', 'bookings', selected)
        download_table(rows.rename(columns={'city':'City', 'room_type':'Room type', 'bookings':'Bookings'}),
                       'booking_city_room', 'Bookings by city and room type')
    elif view == 'Channel and status':
        rows = channels[['category', 'check_in', 'canceled', 'no_show', 'bookings']].copy()
        rows.columns = ['Channel', 'Check-In', 'Canceled', 'No-Show', 'Total']
        download_table(rows, 'booking_channel_status', 'Booking outcomes by channel')
    else:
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
    left, right = chart_columns('arrivals-and-guest-count')
    with left:
        figure(
            monthly('stay', 'stays', selected, arrival=True),
            st.session_state.filter_period + ' stays by scheduled arrival', 'line', 'Recorded stays',
        )
    with right:
        guest_duration_chart(query(*stay_relationship_query('Guest count', selected), label='guest counts and scheduled nights'))
    room_types = query(*stay_relationship_query('Room type', selected), label='stay metrics by room type')
    metric_chart(room_types, 'Stay characteristics by room type', 'stay_room_metric', {
        'Recorded stays': ('stays', 0, ''),
        'Average scheduled nights': ('avg_nights', 2, ''),
        'Average recorded guests': ('avg_guests', 2, ''),
    }, [('stays', 'Recorded stays')])
    left, right = chart_columns('stay-length-and-meal-plan-by-customer')
    with left:
        customer_types = query(*stay_relationship_query('Customer type', selected), label='scheduled nights by customer type')
        figure(
            customer_types.sort_values('avg_nights', ascending=False).rename(columns={'avg_nights': 'value'}),
            'Scheduled stay duration by customer type', 'bar', 'Avg. scheduled nights',
        )
    with right:
        meal_plan_mix(query(*stay_relationship_query('Meal plan', selected), label='meal preferences by customer type'))
    guest_data = pd.DataFrame(columns=['category', 'value'])
    if stays.stays:
        guest_data = pd.DataFrame({
            'category': ['Adults', 'Children'],
            'value': [stays.adults, stays.children],
        })
    chart_pair(
        (guest_data, 'Recorded guest composition', 'bar', 'Guests'),
        (group('stay', 'City', 'stays', selected), 'Recorded stays by city', 'bar', 'Recorded stays'),
    )
    room_type_counts = room_types[['category', 'stays']].rename(columns={'stays': 'value'})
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
    left, right = chart_columns('revenue-trend-and-stay-length')
    with left:
        figure(monthly('booking', 'revenue', selected), st.session_state.filter_period + ' reported revenue by booking date', 'line', 'Reported amount')
    with right:
        revenue_by_stay_length_chart(query(*revenue_by_stay_length_query(selected), label='check-in revenue by stay length'))
    left, right = chart_columns('room-type-and-channel-revenue')
    with left:
        room_types = query(*revenue_performance_query('Room type', selected), label='revenue by room type')
        metric_chart(room_types, 'Revenue performance by room type', 'revenue_room_metric', {
            'Total reported revenue': ('revenue', 2, ''),
            'Check-in associated revenue': ('check_in_revenue', 2, ''),
            'Avg. reported revenue per check-in': ('avg_check_in_revenue', 2, ''),
        }, [('bookings', 'Total bookings'), ('check_in', 'Check-ins')])
    with right:
        channels = query(*revenue_performance_query('Channel', selected), label='revenue by channel')
        metric_chart(channels, 'Revenue performance by channel', 'revenue_channel_metric', {
            'Total reported revenue': ('revenue', 2, ''),
            'Avg. reported revenue per booking': ('avg_revenue', 2, ''),
            'Avg. reported revenue per check-in': ('avg_check_in_revenue', 2, ''),
        }, [('bookings', 'Total bookings'), ('check_in', 'Check-ins')])
    chart_pair(
        (group('booking', 'City', 'revenue', selected), 'Reported revenue by city', 'bar', 'Reported amount'),
        (group('booking', 'Status', 'revenue', selected), 'Reported revenue by booking status', 'bar', 'Reported amount'),
    )
    properties = hotel_performance(selected)
    property_revenue_chart(properties)
    ranking = properties.sort_values(['revenue', 'hotel', 'city'], ascending=[False, True, True])
    download_table(
        ranking[['hotel', 'city', 'revenue']].rename(columns={'revenue': 'value'}),
        'property_revenue', 'Property revenue ranking', value_label='Reported revenue',
    )
