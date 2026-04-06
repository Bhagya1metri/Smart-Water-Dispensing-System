import streamlit as st
import sqlite3
import pandas as pd
from datetime import datetime

# -----------------------------
# Page setup
# -----------------------------
st.set_page_config(
    page_title="Smart Water Dispensing System",
    page_icon="💧",
    layout="wide"
)

# -----------------------------
# Database connection
# -----------------------------
conn = sqlite3.connect("customers.db", check_same_thread=False)
cursor = conn.cursor()

# Create main table
cursor.execute("""
CREATE TABLE IF NOT EXISTS water_sales (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    customer_name TEXT,
    phone TEXT,
    bottles INTEGER,
    liters INTEGER,
    price_per_bottle INTEGER,
    total_amount INTEGER,
    payment_mode TEXT,
    date_time TEXT
)
""")
conn.commit()

# Add due_amount column if missing
try:
    cursor.execute("ALTER TABLE water_sales ADD COLUMN due_amount INTEGER DEFAULT 0")
    conn.commit()
except:
    pass

# -----------------------------
# Title
# -----------------------------
st.title("💧 Smart Water Dispensing Management System")
st.write("Billing, repeat customer history, due tracking, and dashboard")

# -----------------------------
# Billing section
# -----------------------------
st.subheader("🧾 Customer Billing")

col1, col2 = st.columns(2)

with col1:
    customer_name = st.text_input("Customer Name")
    phone = st.text_input("Phone Number")

with col2:
    bottles = st.number_input(
        "Number of 25L Bottles",
        min_value=1,
        step=1,
        value=st.session_state.get("repeat_bottles", 1)
    )

    price_per_bottle = st.number_input(
        "Price per Bottle (₹)",
        min_value=1,
        value=10
    )

payment_mode = st.selectbox(
    "Payment Mode",
    ["Cash", "UPI", "Card"]
)

payment_status = st.selectbox(
    "Payment Status",
    ["Paid", "Due"]
)

# -----------------------------
# Calculations
# -----------------------------
liters = bottles * 25
total_amount = bottles * price_per_bottle

if payment_status == "Paid":
    paid_amount = total_amount
    due_amount = 0
else:
    paid_amount = st.number_input(
        "Amount Paid Now (₹)",
        min_value=0,
        max_value=total_amount,
        value=0
    )
    due_amount = total_amount - paid_amount

# -----------------------------
# Metrics
# -----------------------------
col3, col4, col5 = st.columns(3)

with col3:
    st.metric("💧 Total Liters", f"{liters} L")

with col4:
    st.metric("💰 Total Amount", f"₹ {total_amount}")

with col5:
    st.metric("🧾 Due Amount", f"₹ {due_amount}")

# -----------------------------
# Save transaction
# -----------------------------
if st.button("✅ Save Transaction", use_container_width=True):
    current_time = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    cursor.execute("""
    INSERT INTO water_sales
    (customer_name, phone, bottles, liters, price_per_bottle,
     total_amount, payment_mode, date_time, due_amount)
    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        customer_name,
        phone,
        bottles,
        liters,
        price_per_bottle,
        total_amount,
        payment_mode,
        current_time,
        due_amount
    ))

    conn.commit()
    st.success("Transaction Saved Successfully ✅")

# -----------------------------
# All records
# -----------------------------
st.markdown("---")
st.subheader("📋 All Sales Records")

df = pd.read_sql_query(
    "SELECT * FROM water_sales ORDER BY id DESC",
    conn
)

st.dataframe(df, use_container_width=True)

# -----------------------------
# Daily summary
# -----------------------------
st.markdown("---")
st.subheader("📊 Daily Summary")

if not df.empty:
    total_customers = len(df)
    total_bottles = df["bottles"].sum()
    total_sales = df["total_amount"].sum()

    col6, col7, col8 = st.columns(3)

    with col6:
        st.metric("👥 Customers", total_customers)

    with col7:
        st.metric("🧴 Bottles Sold", total_bottles)

    with col8:
        st.metric("💵 Revenue", f"₹ {total_sales}")

# -----------------------------
# Total due summary
# -----------------------------
st.markdown("---")
st.subheader("💵 Total Pending Due")

if not df.empty and "due_amount" in df.columns:
    total_due = df["due_amount"].sum()
    st.metric("Pending Amount", f"₹ {total_due}")

# -----------------------------
# Search repeat customer
# -----------------------------
st.markdown("---")
st.subheader("🔍 Search Repeat Customer")

search_phone = st.text_input("Enter customer phone number")

if search_phone:
    search_df = pd.read_sql_query(
        "SELECT * FROM water_sales WHERE phone = ? ORDER BY id DESC",
        conn,
        params=(search_phone,)
    )

    if not search_df.empty:
        st.success("Customer history found ✅")

        last_bottles = search_df.iloc[0]["bottles"]
        last_amount = search_df.iloc[0]["total_amount"]

        st.write(f"**Last Order:** {last_bottles} bottle(s)")
        st.write(f"**Last Amount:** ₹ {last_amount}")

        if st.button("🔁 Use Last Order"):
            st.session_state["repeat_bottles"] = last_bottles
            st.success(f"{last_bottles} bottles loaded for quick refill ✅")

        st.dataframe(search_df, use_container_width=True)
    else:
        st.warning("No previous record found")

# -----------------------------
# Sales Dashboard
# -----------------------------
st.markdown("---")
st.subheader("📈 Sales Dashboard")

if not df.empty:
    chart_df = df.copy()

    chart_df["date"] = pd.to_datetime(chart_df["date_time"]).dt.date

    daily_sales = chart_df.groupby("date")["total_amount"].sum()
    daily_bottles = chart_df.groupby("date")["bottles"].sum()
    daily_due = chart_df.groupby("date")["due_amount"].sum()

    st.write("### 💵 Daily Revenue")
    st.line_chart(daily_sales)

    st.write("### 🧴 Bottles Sold")
    st.bar_chart(daily_bottles)

    st.write("### 🧾 Pending Due Trend")
    st.line_chart(daily_due)
else:
    st.info("No sales data available for dashboard")