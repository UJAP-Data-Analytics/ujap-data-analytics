# UJAP Analytics – Membership Registration and Reporting

A simple Streamlit application for public member registration and private administrator reporting.

## Project files

- `app.py` – registration form and administrator dashboard.
- `database.py` – SQLite database, validation, duplicate checks and Excel export.
- `auth.py` – administrator authentication.
- `make_password_hash.py` – creates a secure bcrypt password hash.
- `requirements.txt` – Python packages.
- `.streamlit/secrets.toml.example` – example secret settings.
- `.gitignore` – excludes passwords, database files and temporary files.

## 1. Run locally in JupyterLab

Open a JupyterLab Terminal. Run these commands from the project folder:

```bash
python -m venv .venv
```

Activate the environment:

**Windows**
```bash
.venv\Scripts\activate
```

**Mac/Linux**
```bash
source .venv/bin/activate
```

Install packages:

```bash
pip install -r requirements.txt
```

Create an administrator password hash:

```bash
python make_password_hash.py
```

Create a file called `.streamlit/secrets.toml` and add:

```toml
admin_username = "ujap_admin"
admin_password_hash = "PASTE_THE_HASH_HERE"
```

Do not share or commit `secrets.toml`.

Start the application:

```bash
streamlit run app.py
```

Streamlit will show a local URL, normally `http://localhost:8501`.

You can run the Streamlit application from the JupyterLab Terminal. Do not run `streamlit run app.py` inside a normal notebook cell.

## 2. Test the application

1. Open the local URL.
2. Submit a test registration.
3. Try submitting the same email address again. It should be rejected.
4. Select **Administrator** in the sidebar.
5. Sign in with the username and password you configured.
6. Check the summary figures, filters, records, incomplete records and possible duplicates.
7. Download the Excel export and confirm the data.

The database file `ujap_members.db` is created automatically in the project folder. Keep a backup of this file because it contains the registration records.

## 3. Deploying to Streamlit Community Cloud

1. Push the project to a private GitHub repository.
2. Create a Streamlit Community Cloud app and select `app.py` as the entry point.
3. Add the administrator settings under the app's **Secrets** settings:

```toml
admin_username = "ujap_admin"
admin_password_hash = "YOUR_BCRYPT_HASH"
```

4. Deploy and test the public registration page and administrator login.

### Important database deployment note

This starter project uses SQLite so that you can test it locally. Streamlit Community Cloud does not guarantee persistence of files stored in the app's local filesystem. A local SQLite database may be lost when the app is restarted or redeployed.

Before collecting real member information online, replace the SQLite storage layer with a persistent hosted database such as Supabase PostgreSQL. Do not treat the local SQLite setup as production storage on Streamlit Community Cloud.

## 4. Privacy and security notes

- The registration page does not display submitted member records.
- The administrator page requires a username and bcrypt password hash.
- Password hashes and secrets must not be committed to GitHub.
- Use a private repository for the source code.
- Restrict administrator access to trusted people.
- Collect only information UJAP needs and provide members with a suitable privacy notice.
- This is a starter application. Before public launch, add stronger operational controls such as database backups, access logging, rate limiting and a tested hosted database.

## 5. Current duplicate checks

New registrations are checked against existing records using:
- Email address.
- Student number, when supplied.
- Membership ID, when supplied.

The dashboard also flags existing records that share any of those values. Blank student numbers and Membership IDs are allowed.
