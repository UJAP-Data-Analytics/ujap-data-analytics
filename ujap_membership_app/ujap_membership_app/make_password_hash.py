"""Run this once to create a bcrypt password hash for your admin account."""
import getpass
import bcrypt

password = getpass.getpass("Choose an administrator password: ")
confirm = getpass.getpass("Confirm password: ")

if password != confirm:
    raise SystemExit("Passwords do not match.")

if len(password) < 12:
    raise SystemExit("Use a password with at least 12 characters.")

hashed = bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")
print("\nAdd this value to .streamlit/secrets.toml as admin_password_hash:\n")
print(hashed)
