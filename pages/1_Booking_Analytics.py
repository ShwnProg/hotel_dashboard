import streamlit as st
from dashboard import show_booking

# A direct link can load this page before Streamlit registers navigation.
if 'selected_filters' not in st.session_state:
    from app import main
    main()
else:
    show_booking()
