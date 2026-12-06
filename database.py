"""Connect to MySQL and return query results as Pandas DataFrames."""
import os
import pandas as pd
import streamlit as st
import mysql.connector


@st.cache_data(ttl=300, show_spinner=False)
def run_query(sql, params=()):
    """Execute a read-only SELECT with bound parameters; close every connection."""
    try:
        settings = dict(st.secrets.get('mysql', {}))
    except (FileNotFoundError, st.errors.StreamlitSecretNotFoundError):
        settings = {}
    config = {
        'host': os.getenv('HOTEL_DB_HOST', settings.get('host', '127.0.0.1')),
        'port': int(os.getenv('HOTEL_DB_PORT', settings.get('port', 3306))),
        'user': os.getenv('HOTEL_DB_USER', settings.get('user', 'root')),
        'password': os.getenv('HOTEL_DB_PASSWORD', settings.get('password', '')),
        'database': 'hotel_dw', 'connection_timeout': 5,
    }
    connection = mysql.connector.connect(**config)
    try:
        cursor = connection.cursor()
        try:
            cursor.execute(sql, params)
            return pd.DataFrame(cursor.fetchall(), columns=cursor.column_names)
        finally:
            cursor.close()
    finally:
        connection.close()
