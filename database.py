"""Connect to MySQL and return query results as Pandas DataFrames."""
from collections.abc import Mapping
from contextlib import closing
import os
from pathlib import Path

import mysql.connector
import pandas as pd
import streamlit as st


class WarehouseConfigurationError(ValueError):
    """A local setting needs to be corrected before connecting to MySQL."""


def connection_settings():
    """Read local credentials and apply any HOTEL_DB environment overrides."""
    try:
        settings = st.secrets.get('mysql', {})
    except (FileNotFoundError, st.errors.StreamlitSecretNotFoundError):
        if Path('.streamlit/secrets.toml').is_file():
            raise WarehouseConfigurationError(
                'Check the TOML syntax in .streamlit/secrets.toml.'
            ) from None
        settings = {}

    if not isinstance(settings, Mapping):
        raise WarehouseConfigurationError('Use a [mysql] section in .streamlit/secrets.toml.')

    port_value = os.getenv('HOTEL_DB_PORT', settings.get('port', 3306))
    try:
        port = int(port_value)
    except (TypeError, ValueError):
        raise WarehouseConfigurationError(
            'Set the MySQL port to a whole number in .streamlit/secrets.toml or HOTEL_DB_PORT.'
        ) from None
    if not 1 <= port <= 65535:
        raise WarehouseConfigurationError('Set the MySQL port between 1 and 65535.')

    return {
        'host': os.getenv('HOTEL_DB_HOST', settings.get('host', '127.0.0.1')),
        'port': port,
        'user': os.getenv('HOTEL_DB_USER', settings.get('user', 'root')),
        'password': os.getenv('HOTEL_DB_PASSWORD', settings.get('password', '')),
        'database': 'hotel_dw',
        'connection_timeout': 5,
    }


@st.cache_data(ttl=300, show_spinner=False)
def run_query(sql, params=()):
    """Execute a SELECT, returning a DataFrame with the SQL result columns."""
    with closing(mysql.connector.connect(**connection_settings())) as connection:
        with closing(connection.cursor()) as cursor:
            cursor.execute(sql, params)
            rows = cursor.fetchall()
            return pd.DataFrame(rows, columns=cursor.column_names)
