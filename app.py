import streamlit as st
import pandas as pd
import gspread
from oauth2client.service_account import ServiceAccountCredentials
from datetime import datetime
import uuid
import time

# ---------------- PAGE CONFIG ---------------- #

st.set_page_config(
    page_title="Village Shop",
    page_icon="🏪",
    layout="wide"
)

# ---------------- CUSTOM UI ---------------- #

st.markdown(
    """
    <style>

    .main {
        background-color: #0e1117;
    }

    .stMetric {
        background-color: #1c1f26;
        padding: 15px;
        border-radius: 12px;
        border: 1px solid #2d323d;
    }

    .stButton button {
        width: 100%;
        border-radius: 10px;
        height: 45px;
        font-weight: 600;
    }

    .stTextInput input,
    .stNumberInput input,
    .stSelectbox div {
        border-radius: 10px;
    }

    </style>
    """,
    unsafe_allow_html=True
)

# ---------------- GOOGLE SHEETS ---------------- #

scope = [
    "https://spreadsheets.google.com/feeds",
    "https://www.googleapis.com/auth/drive"
]

creds_dict = dict(st.secrets["gcp_service_account"])

creds = ServiceAccountCredentials.from_json_keyfile_dict(
    creds_dict,
    scope
)

client = gspread.authorize(creds)

sheet = client.open("Shop_Logbook")

sales_sheet = sheet.worksheet("Sales")
purchase_sheet = sheet.worksheet("Purchases")
debt_sheet = sheet.worksheet("DebtPayments")

# ---------------- LOAD DATA ---------------- #

@st.cache_data(ttl=60)
def load_data():

    sales_data = sales_sheet.get_all_records()
    purchase_data = purchase_sheet.get_all_records()
    debt_data = debt_sheet.get_all_records()

    sales_df = pd.DataFrame(sales_data)
    purchase_df = pd.DataFrame(purchase_data)
    debt_df = pd.DataFrame(debt_data)

    return sales_df, purchase_df, debt_df

sales_df, purchase_df, debt_df = load_data()

# ---------------- CLEAN DATA ---------------- #

if not sales_df.empty:

    sales_df["date"] = pd.to_datetime(
        sales_df["date"],
        errors="coerce"
    )

    sales_df["amount"] = pd.to_numeric(
        sales_df["amount"],
        errors="coerce"
    )

    sales_df["quantity"] = pd.to_numeric(
        sales_df["quantity"],
        errors="coerce"
    )

if not purchase_df.empty:

    purchase_df["date"] = pd.to_datetime(
        purchase_df["date"],
        errors="coerce"
    )

    purchase_df["amount"] = pd.to_numeric(
        purchase_df["amount"],
        errors="coerce"
    )

    purchase_df["quantity"] = pd.to_numeric(
        purchase_df["quantity"],
        errors="coerce"
    )

if not debt_df.empty:

    debt_df["date"] = pd.to_datetime(
        debt_df["date"],
        errors="coerce"
    )

    debt_df["amount_paid"] = pd.to_numeric(
        debt_df["amount_paid"],
        errors="coerce"
    )

# ---------------- SIDEBAR ---------------- #

st.sidebar.title("🏪 Village Shop")
st.sidebar.caption("Simple Retail Management")

page = st.sidebar.radio(
    "Navigation",
    [
        "Dashboard",
        "Add Sale",
        "Add Purchase",
        "Udhar Book",
        "Reports"
    ]
)

st.title("🏪 Shop Logbook")

# =========================================================
# DASHBOARD
# =========================================================

if page == "Dashboard":

    st.header("📊 Dashboard")

    filter_option = st.selectbox(
        "View",
        ["Today", "This Month", "All Time"]
    )

    filtered_sales_df = sales_df.copy()
    filtered_purchase_df = purchase_df.copy()
    filtered_debt_df = debt_df.copy()

    today_date = pd.Timestamp.today().date()

    current_month = datetime.now().strftime("%Y-%m")

    if filter_option == "Today":

        filtered_sales_df = filtered_sales_df[
            filtered_sales_df["date"].dt.date == today_date
        ]

        filtered_purchase_df = filtered_purchase_df[
            filtered_purchase_df["date"].dt.date == today_date
        ]

        filtered_debt_df = filtered_debt_df[
            filtered_debt_df["date"].dt.date == today_date
        ]

    elif filter_option == "This Month":

        filtered_sales_df = filtered_sales_df[
            filtered_sales_df["date"].dt.strftime("%Y-%m")
            == current_month
        ]

        filtered_purchase_df = filtered_purchase_df[
            filtered_purchase_df["date"].dt.strftime("%Y-%m")
            == current_month
        ]

        filtered_debt_df = filtered_debt_df[
            filtered_debt_df["date"].dt.strftime("%Y-%m")
            == current_month
        ]

    # ---------------- METRICS ---------------- #

    total_sales = (
        filtered_sales_df["amount"].sum()
        if not filtered_sales_df.empty
        else 0
    )

    total_purchases = (
        filtered_purchase_df["amount"].sum()
        if not filtered_purchase_df.empty
        else 0
    )

    total_udhar_given = (
        filtered_sales_df[
            filtered_sales_df["payment_mode"] == "Udhar"
        ]["amount"].sum()
        if not filtered_sales_df.empty
        else 0
    )

    total_debt_paid = (
        filtered_debt_df["amount_paid"].sum()
        if not filtered_debt_df.empty
        else 0
    )

    pending_udhar = total_udhar_given - total_debt_paid

    total_cash_sales = (
        filtered_sales_df[
            filtered_sales_df["payment_mode"] == "Cash"
        ]["amount"].sum()
        if not filtered_sales_df.empty
        else 0
    )

    total_online_sales = (
        filtered_sales_df[
            filtered_sales_df["payment_mode"] == "Online"
        ]["amount"].sum()
        if not filtered_sales_df.empty
        else 0
    )

    profit_estimate = total_sales - total_purchases

    col1, col2 = st.columns(2)

    with col1:
        st.metric("💰 Total Sales", f"₹{total_sales}")
        st.metric("💵 Cash Sales", f"₹{total_cash_sales}")
        st.metric("📒 Pending Udhar", f"₹{pending_udhar}")

    with col2:
        st.metric("🛒 Purchases", f"₹{total_purchases}")
        st.metric("💳 Online Sales", f"₹{total_online_sales}")
        st.metric("📈 Estimated Profit", f"₹{profit_estimate}")

    st.divider()

    # ---------------- PRODUCT INSIGHTS ---------------- #

    monthly_sales_df = filtered_sales_df

    revenue_sales = (
        monthly_sales_df
        .groupby("item")["amount"]
        .sum()
        .sort_values(ascending=False)
    )

    quantity_sales = (
        monthly_sales_df
        .groupby("item")["quantity"]
        .sum()
        .sort_values(ascending=False)
    )

    highest_revenue_product = "N/A"
    highest_revenue_amount = 0

    lowest_revenue_product = "N/A"
    lowest_revenue_amount = 0

    most_sold_product = "N/A"
    most_sold_quantity = 0

    least_sold_product = "N/A"
    least_sold_quantity = 0

    if not revenue_sales.empty:

        highest_revenue_product = revenue_sales.idxmax()
        highest_revenue_amount = revenue_sales.max()

        lowest_revenue_product = revenue_sales.idxmin()
        lowest_revenue_amount = revenue_sales.min()

    if not quantity_sales.empty:

        most_sold_product = quantity_sales.idxmax()
        most_sold_quantity = quantity_sales.max()

        least_sold_product = quantity_sales.idxmin()
        least_sold_quantity = quantity_sales.min()

    st.subheader("📦 Product Insights")

    col1, col2, col3, col4 = st.columns(4)

    with col1:
        st.metric(
            "💰 Highest Revenue",
            highest_revenue_product,
            f"₹{highest_revenue_amount}"
        )

    with col2:
        st.metric(
            "📦 Most Sold Qty",
            most_sold_product,
            f"{most_sold_quantity} units"
        )

    with col3:
        st.metric(
            "📉 Lowest Revenue",
            lowest_revenue_product,
            f"₹{lowest_revenue_amount}"
        )

    with col4:
        st.metric(
            "📉 Least Sold Qty",
            least_sold_product,
            f"{least_sold_quantity} units"
        )

    st.divider()

    # ---------------- CATEGORY INSIGHTS ---------------- #

    st.subheader("🏷 Category Insights")

    category_sales = (
        monthly_sales_df
        .dropna(subset=["category"])
        .groupby("category")["amount"]
        .sum()
        .sort_values(ascending=False)
    )

    if not category_sales.empty:

        top_category = category_sales.idxmax()
        top_category_amount = category_sales.max()

        least_category = category_sales.idxmin()
        least_category_amount = category_sales.min()

        col1, col2 = st.columns(2)

        with col1:
            st.metric(
                "🔥 Top Category",
                top_category,
                f"₹{top_category_amount}"
            )

        with col2:
            st.metric(
                "📉 Lowest Category",
                least_category,
                f"₹{least_category_amount}"
            )

    st.divider()

    # ---------------- TOP PRODUCTS ---------------- #

    st.subheader("📦 Top Products")

    product_table = (
        monthly_sales_df
        .groupby("item")[["amount", "quantity"]]
        .sum()
        .sort_values(by="amount", ascending=False)
        .head(5)
    )

    st.dataframe(
        product_table,
        use_container_width=True
    )

    st.divider()

    # ---------------- RECENT SALES ---------------- #

    st.subheader("🧾 Recent Sales")

    recent_sales = (
        filtered_sales_df
        .sort_values(by="date", ascending=False)
        .head(5)
    )

    st.dataframe(
        recent_sales,
        use_container_width=True
    )

# =========================================================
# ADD SALE
# =========================================================

if page == "Add Sale":

    st.header("➕ Add Sale")

    col1, col2 = st.columns(2)

    with col1:

        item = st.text_input("Item Name")

        category = st.selectbox(
            "Category",
            [
                "Grocery",
                "Snacks",
                "Cold Drink",
                "Vegetables",
                "Dairy",
                "Stationary",
                "Tobacco",
                "Other"
            ]
        )

        quantity = st.number_input(
            "Quantity",
            min_value=1,
            step=1
        )

    with col2:

        unit = st.selectbox(
            "Unit",
            [
                "Piece",
                "Packet",
                "Bottle",
                "Kg",
                "Litre",
                "Other"
            ]
        )

        amount = st.number_input(
            "Amount",
            min_value=0,
            step=1
        )

        payment_mode = st.selectbox(
            "Payment Mode",
            ["Cash", "Online", "Udhar"]
        )

    customer = st.text_input(
        "Customer Name (only for Udhar)"
    )

    note = st.text_input("Note")

    if st.button("Save Sale"):

        if item.strip() == "":
            st.error("Please enter item name")

        elif amount <= 0:
            st.error("Amount must be greater than 0")

        elif payment_mode == "Udhar" and customer.strip() == "":
            st.error("Customer name required for Udhar")

        else:

            sale_id = str(uuid.uuid4())[:8]

            current_date = datetime.now().strftime("%Y-%m-%d")

            sales_sheet.append_row([
                sale_id,
                current_date,
                item,
                category,
                quantity,
                unit,
                amount,
                payment_mode,
                customer,
                note
            ])

            st.success("Sale Saved Successfully ✅")

            time.sleep(1)

            st.rerun()

    st.divider()

    st.subheader("📋 Recent Sales")

    recent_sales = sales_df.tail(10)

    st.dataframe(
        recent_sales,
        use_container_width=True
    )

# =========================================================
# ADD PURCHASE
# =========================================================

if page == "Add Purchase":

    st.header("🛒 Add Purchase")

    col1, col2 = st.columns(2)

    with col1:

        purchase_item = st.text_input("Purchase Item")

        purchase_category = st.selectbox(
            "Category",
            [
                "Grocery",
                "Snacks",
                "Cold Drink",
                "Vegetables",
                "Dairy",
                "Stationary",
                "Other"
            ],
            key="purchase_category"
        )

        purchase_quantity = st.number_input(
            "Quantity",
            min_value=1,
            step=1,
            key="purchase_quantity"
        )

    with col2:

        purchase_unit = st.selectbox(
            "Unit",
            [
                "Piece",
                "Packet",
                "Bottle",
                "Kg",
                "Litre",
                "Other"
            ],
            key="purchase_unit"
        )

        purchase_amount = st.number_input(
            "Purchase Amount",
            min_value=0.0,
            key="purchase_amount"
        )

        purchase_payment = st.selectbox(
            "Payment Mode",
            ["Cash", "Online", "Debt"],
            key="purchase_payment"
        )

    supplier = st.text_input("Supplier")

    purchase_note = st.text_input(
        "Purchase Note",
        key="purchase_note"
    )

    if st.button("Save Purchase"):

        if purchase_item.strip() == "":
            st.error("Please enter item name")

        elif purchase_amount <= 0:
            st.error("Amount must be greater than 0")

        elif supplier.strip() == "":
            st.error("Supplier name required")

        else:

            purchase_id = str(uuid.uuid4())[:8]

            current_date = datetime.now().strftime("%Y-%m-%d")

            purchase_sheet.append_row([
                purchase_id,
                current_date,
                purchase_item,
                purchase_category,
                purchase_quantity,
                purchase_unit,
                purchase_amount,
                supplier,
                purchase_payment,
                purchase_note
            ])

            st.success("Purchase Saved Successfully ✅")

            time.sleep(1)

            st.rerun()

    st.divider()

    st.subheader("📋 Recent Purchases")

    recent_purchase = purchase_df.tail(10)

    st.dataframe(
        recent_purchase,
        use_container_width=True
    )

# =========================================================
# UDHAR BOOK
# =========================================================

if page == "Udhar Book":

    st.header("📒 Udhar Book")

    if sales_df.empty:

        st.info("No sales data available.")

    else:

        udhar_sales = sales_df[
            sales_df["payment_mode"] == "Udhar"
        ]

        total_udhar = (
            udhar_sales.groupby("customer")["amount"]
            .sum()
            .reset_index()
        )

        total_paid = (
            debt_df.groupby("customer")["amount_paid"]
            .sum()
            .reset_index()
            if not debt_df.empty
            else pd.DataFrame(columns=["customer", "amount_paid"])
        )

        debt_summary = pd.merge(
            total_udhar,
            total_paid,
            on="customer",
            how="left"
        )

        debt_summary["amount_paid"] = (
            debt_summary["amount_paid"]
            .fillna(0)
        )

        debt_summary["Pending Amount"] = (
            debt_summary["amount"]
            - debt_summary["amount_paid"]
        )

        debt_summary = debt_summary[
            ["customer", "Pending Amount"]
        ]

        debt_summary.columns = [
            "Customer",
            "Pending Amount"
        ]

        st.dataframe(
            debt_summary,
            use_container_width=True
        )

        st.divider()

        st.subheader("💰 Record Debt Payment")

        customer_list = (
            debt_summary["Customer"].tolist()
        )

        selected_customer = st.selectbox(
            "Customer",
            customer_list
        )

        paid_amount = st.number_input(
            "Amount Paid",
            min_value=0.0
        )

        payment_mode = st.selectbox(
            "Payment Mode",
            ["Cash", "Online"]
        )

        payment_note = st.text_input("Note")

        if st.button("Save Payment"):

            payment_id = str(uuid.uuid4())[:8]

            current_date = datetime.now().strftime("%Y-%m-%d")

            debt_sheet.append_row([
                payment_id,
                current_date,
                selected_customer,
                paid_amount,
                payment_mode,
                payment_note
            ])

            st.success("Debt Payment Recorded ✅")

            time.sleep(1)

            st.rerun()

# =========================================================
# REPORTS
# =========================================================

if page == "Reports":

    st.header("📑 Monthly Reports")

    if sales_df.empty:

        st.info("No report data available.")
        st.stop()

    month_options = sorted(
        sales_df["date"].dt.strftime("%Y-%m").unique(),
        reverse=True
    )

    selected_month = st.selectbox(
        "Select Month",
        month_options
    )

    customer_options = ["All Customers"] + sorted(
        sales_df["customer"]
        .dropna()
        .unique()
        .tolist()
    )

    selected_customer = st.selectbox(
        "Select Customer",
        customer_options
    )

    monthly_sales = sales_df[
        sales_df["date"].dt.strftime("%Y-%m")
        == selected_month
    ]

    monthly_debts = debt_df[
        debt_df["date"].dt.strftime("%Y-%m")
        == selected_month
    ]

    if selected_customer != "All Customers":

        monthly_sales = monthly_sales[
            monthly_sales["customer"]
            == selected_customer
        ]

        monthly_debts = monthly_debts[
            monthly_debts["customer"]
            == selected_customer
        ]

    monthly_udhar = (
        monthly_sales[
            monthly_sales["payment_mode"] == "Udhar"
        ]["amount"].sum()
    )

    monthly_paid = (
        monthly_debts["amount_paid"].sum()
    )

    previous_sales = sales_df[
        sales_df["date"].dt.strftime("%Y-%m")
        < selected_month
    ]

    previous_debts = debt_df[
        debt_df["date"].dt.strftime("%Y-%m")
        < selected_month
    ]

    if selected_customer != "All Customers":

        previous_sales = previous_sales[
            previous_sales["customer"]
            == selected_customer
        ]

        previous_debts = previous_debts[
            previous_debts["customer"]
            == selected_customer
        ]

    carry_forward = (
        previous_sales[
            previous_sales["payment_mode"] == "Udhar"
        ]["amount"].sum()
        -
        previous_debts["amount_paid"].sum()
    )

    pending_end = (
        carry_forward
        + monthly_udhar
        - monthly_paid
    )

    col1, col2 = st.columns(2)

    with col1:
        st.metric(
            "Carry Forward",
            f"₹{carry_forward}"
        )

        st.metric(
            "New Udhar",
            f"₹{monthly_udhar}"
        )

    with col2:
        st.metric(
            "Paid This Month",
            f"₹{monthly_paid}"
        )

        st.metric(
            "Pending End",
            f"₹{pending_end}"
        )

st.caption("Built for simple village shop management 🏪")
