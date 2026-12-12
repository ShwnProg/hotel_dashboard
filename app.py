# Start here: streamlit run app.py.
from pathlib import Path

import streamlit as st
from dashboard import show_overview, filters


def main():
    st.set_page_config(page_title='Hotel Analytics', page_icon=':material/analytics:', layout='wide')
    st.html(Path(__file__).with_name('dashboard.css'))

    pages = [
        st.Page(show_overview, title='Overview', icon=':material/dashboard:', default=True),
        st.Page('pages/1_Booking_Analytics.py', title='Bookings', icon=':material/calendar_month:'),
        st.Page('pages/2_Stay_Analytics.py', title='Stays', icon=':material/bed:'),
        st.Page('pages/3_Revenue_Analytics.py', title='Revenue', icon=':material/bar_chart:'),
    ]
    page = st.navigation(pages, position='hidden')

    with st.sidebar:
        st.markdown('## Hotel Analytics')
        for link in pages:
            st.page_link(link)

    # Keep filter widgets in the entry point so their state persists across pages.
    st.session_state["selected_filters"] = filters(booking=page.title == 'Bookings')
    page.run()


if __name__ == '__main__':
    main()
