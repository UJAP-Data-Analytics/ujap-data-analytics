import os
import bcrypt
import streamlit as st


def _get_setting(key, default=None):
    try:
        value = st.secrets.get(key, default)
        if value is not None:
            return value
    except Exception:
        pass
    return os.getenv(key.upper(), default)


def verify_admin(username, password):
    expected_username = _get_setting("admin_username")
    password_hash = _get_setting("admin_password_hash")

    if not expected_username or not password_hash:
        return False

    try:
        return (
            username == expected_username
            and bcrypt.checkpw(password.encode("utf-8"), password_hash.encode("utf-8"))
        )
    except (ValueError, TypeError):
        return False
