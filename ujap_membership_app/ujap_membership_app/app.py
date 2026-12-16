import os
import streamlit as st
import pandas as pd

from database import (
    init_db, add_member, get_members, get_dashboard_data,
    export_members_excel, validate_member
)
from auth import verify_admin

st.set_page_config(
    page_title="UJAP Analytics | Membership",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded",
)

init_db()

st.sidebar.title("UJAP Analytics")
page = st.sidebar.radio("Navigate", ["Member Registration", "Administrator"])

st.sidebar.caption("Membership Registration and Reporting")


def registration_page():
    st.title("UJAP Membership Registration")
    st.write(
        "Complete this form to register as a UJAP member. "
        "Your information will only be available to authorised administrators."
    )
    st.caption("* Required fields")

    with st.form("membership_form", clear_on_submit=True):
        st.subheader("Personal information")
        c1, c2 = st.columns(2)
        with c1:
            student_number = st.text_input("Student Number (optional)")
            membership_id = st.text_input("Membership ID (optional)")
            first_name = st.text_input("First Name *")
            middle_name = st.text_input("Middle Name (optional)")
            last_name = st.text_input("Last Name *")
            gender = st.selectbox("Gender *", ["", "Female", "Male", "Prefer not to say", "Other"])
            date_of_birth = st.date_input(
                "Date of Birth *",
                value=None,
                min_value=pd.Timestamp("1900-01-01").date(),
                max_value=pd.Timestamp.today().date(),
            )
        with c2:
            email = st.text_input("Email Address *")
            phone = st.text_input("Phone Number *", help="Include your country code where possible, e.g. +27.")
            country = st.text_input("Country *", value="South Africa")
            province = st.text_input("Province *")
            city = st.text_input("City/Town *")
            campus = st.text_input("Campus *")
        st.subheader("Academic and membership information")
        c3, c4 = st.columns(2)
        with c3:
            faculty = st.text_input("Faculty *")
            course = st.text_input("Course *")
            career_interests = st.text_input("Career Interests (optional)")
        with c4:
            study_level = st.selectbox(
                "Study Level *",
                ["", "Undergraduate", "Honours", "Postgraduate Diploma", "Masters", "Doctoral", "Other", "Not currently studying"],
            )
            graduation_year = st.number_input(
                "Expected Graduation Year (optional)",
                min_value=0, max_value=2100, value=0, step=1,
                help="Leave as 0 if this does not apply.",
            )
            membership_type = st.selectbox(
                "Membership Type *",
                ["", "Active", "Associate", "Other"],
            )

        submitted = st.form_submit_button("Submit registration", type="primary", use_container_width=True)

    if submitted:
        member = {
            "student_number": student_number.strip(),
            "membership_id": membership_id.strip(),
            "first_name": first_name.strip(),
            "middle_name": middle_name.strip(),
            "last_name": last_name.strip(),
            "gender": gender,
            "date_of_birth": date_of_birth.isoformat() if date_of_birth else "",
            "email": email.strip().lower(),
            "phone": phone.strip(),
            "country": country.strip(),
            "province": province.strip(),
            "city": city.strip(),
            "campus": campus.strip(),
            "faculty": faculty.strip(),
            "course": course.strip(),
            "career_interests": career_interests.strip(),
            "study_level": study_level,
            "expected_graduation_year": int(graduation_year) if graduation_year else None,
            "membership_type": membership_type,
        }
        errors = validate_member(member)
        if errors:
            for error in errors:
                st.error(error)
        else:
            result = add_member(member)
            if result["success"]:
                st.success("Thank you. Your registration has been submitted successfully.")
            else:
                st.error(result["message"])


def administrator_page():
    st.title("Administrator Dashboard")
    if not st.session_state.get("admin_authenticated", False):
        st.write("Sign in to view membership records and reporting.")
        with st.form("admin_login"):
            username = st.text_input("Administrator username")
            password = st.text_input("Password", type="password")
            login = st.form_submit_button("Sign in", type="primary")
        if login:
            if verify_admin(username, password):
                st.session_state["admin_authenticated"] = True
                st.rerun()
            else:
                st.error("Incorrect username or password.")
        st.info(
            "Set the administrator username and password hash in Streamlit secrets "
            "or environment variables. See README.md for setup instructions."
        )
        return

    top1, top2 = st.columns([5, 1])
    with top1:
        st.success("You are signed in as an administrator.")
    with top2:
        if st.button("Sign out"):
            st.session_state["admin_authenticated"] = False
            st.rerun()

    data = get_dashboard_data()
    df = data["members"]
    if df.empty:
        st.info("No registrations have been submitted yet.")
        return

    st.subheader("Membership overview")
    filter_cols = st.columns(5)
    filter_options = {
        "Campus": ("campus", filter_cols[0]),
        "Faculty": ("faculty", filter_cols[1]),
        "Gender": ("gender", filter_cols[2]),
        "Study Level": ("study_level", filter_cols[3]),
        "Membership Type": ("membership_type", filter_cols[4]),
    }
    selected = {}
    for label, (column, container) in filter_options.items():
        values = sorted([str(v) for v in df[column].dropna().unique() if str(v).strip()])
        with container:
            selected[column] = st.multiselect(label, values, default=[])

    filtered = df.copy()
    for column, values in selected.items():
        if values:
            filtered = filtered[filtered[column].astype(str).isin(values)]

    k1, k2, k3, k4 = st.columns(4)
    k1.metric("Registered members", f"{len(filtered):,}")
    k2.metric("Campuses", f"{filtered['campus'].nunique():,}")
    k3.metric("Faculties", f"{filtered['faculty'].nunique():,}")
    k4.metric("Incomplete records", f"{data['incomplete_count']:,}")

    st.subheader("Membership statistics")
    chart_left, chart_right = st.columns(2)
    charts = [
        ("Members by campus", "campus"),
        ("Members by faculty", "faculty"),
        ("Gender distribution", "gender"),
        ("Study-level distribution", "study_level"),
        ("Membership-type distribution", "membership_type"),
    ]
    for index, (heading, column) in enumerate(charts):
        target = chart_left if index % 2 == 0 else chart_right
        with target:
            st.markdown(f"**{heading}**")
            counts = filtered[column].replace("", "Not supplied").fillna("Not supplied").value_counts()
            if not counts.empty:
                st.bar_chart(counts)
            else:
                st.caption("No data available for this selection.")

    st.markdown("**Registration trend**")
    trend = filtered.copy()
    trend["registration_date"] = pd.to_datetime(trend["registration_date"], errors="coerce")
    trend = trend.dropna(subset=["registration_date"])
    if not trend.empty:
        trend = trend.set_index(trend["registration_date"].dt.to_period("M").dt.to_timestamp())
        monthly = trend.resample("MS").size()
        st.line_chart(monthly)
    else:
        st.caption("No registration dates are available.")

    st.divider()
    st.subheader("Member records")
    search = st.text_input("Search by name, email, student number or membership ID")
    records = filtered.copy()
    if search.strip():
        term = search.strip().lower()
        searchable = records.astype(str).apply(lambda col: col.str.lower().str.contains(term, na=False))
        records = records[searchable.any(axis=1)]

    incomplete = records[
        records[["first_name", "last_name", "email", "phone", "campus", "faculty"]]
        .apply(lambda row: any(not str(value).strip() for value in row), axis=1)
    ]
    st.caption(f"Showing {len(records):,} records. {len(incomplete):,} of these have missing key details.")
    display_columns = [
        "member_id", "student_number", "membership_id", "first_name", "middle_name",
        "last_name", "gender", "date_of_birth", "email", "phone", "country",
        "province", "city", "campus", "faculty", "course", "career_interests",
        "study_level", "expected_graduation_year", "membership_type", "registration_date",
    ]
    st.dataframe(records[display_columns], use_container_width=True, hide_index=True)

    with st.expander("Review incomplete records"):
        st.dataframe(incomplete[display_columns], use_container_width=True, hide_index=True)

    with st.expander("Review possible duplicate records"):
        duplicate_rows = data["duplicates"]
        if duplicate_rows.empty:
            st.success("No possible duplicates were found.")
        else:
            st.warning(f"{len(duplicate_rows):,} records are part of a possible duplicate group.")
            st.dataframe(duplicate_rows[display_columns], use_container_width=True, hide_index=True)

    excel_bytes = export_members_excel(filtered)
    st.download_button(
        "Download filtered records (Excel)",
        data=excel_bytes,
        file_name="ujap_members.xlsx",
        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    )


if page == "Member Registration":
    registration_page()
else:
    administrator_page()
