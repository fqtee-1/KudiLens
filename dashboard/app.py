import streamlit as st
import pandas as pd
import plotly.express as px
from pathlib import Path
from datetime import date
import uuid

# Project paths
BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data" / "processed"
REPORT_DIR = BASE_DIR / "reports"
USER_DATA_DIR = BASE_DIR / "data"
USER_TRANSACTIONS_FILE = USER_DATA_DIR / "user_transactions.csv"

st.set_page_config(
    page_title="KudiLens | Financial Intelligence",
    page_icon="💰",
    layout="wide"
)

# Load datasets
@st.cache_data
def load_data():
    payments = pd.read_csv(DATA_DIR / "payments.csv")
    expenses = pd.read_csv(DATA_DIR / "employee_expenses.csv")
    budgets = pd.read_csv(DATA_DIR / "budgets.csv")
    invoices = pd.read_csv(DATA_DIR / "invoices.csv")
    cashflow = pd.read_csv(REPORT_DIR / "monthly_cash_flow.csv")
    forecast = pd.read_csv(REPORT_DIR / "cash_flow_forecast.csv")

    return payments, expenses, budgets, invoices, cashflow, forecast

try:
    payments, expenses, budgets, invoices, cashflow, forecast = load_data()

except Exception as error:
    st.error(f"Unable to load project data: {error}")
    st.stop()


# User transaction ledger: keeps uploaded and manually entered records
# separate from the original sample dataset.
TRANSACTION_COLUMNS = [
    "transaction_id", "date", "description",
    "transaction_type", "category", "amount"
]


def load_user_transactions():
    USER_DATA_DIR.mkdir(parents=True, exist_ok=True)

    if USER_TRANSACTIONS_FILE.exists():
        records = pd.read_csv(USER_TRANSACTIONS_FILE)
        for column in TRANSACTION_COLUMNS:
            if column not in records.columns:
                records[column] = None
        records["date"] = pd.to_datetime(records["date"], errors="coerce")
        records["amount"] = pd.to_numeric(records["amount"], errors="coerce")
        records = records.dropna(subset=["date", "amount"])
        records = records[records["transaction_type"].isin(["Income", "Expense"])]
        return records[TRANSACTION_COLUMNS]

    return pd.DataFrame(columns=TRANSACTION_COLUMNS)


def save_user_transactions(new_records):
    USER_DATA_DIR.mkdir(parents=True, exist_ok=True)

    existing = load_user_transactions()
    combined = pd.concat([existing, new_records], ignore_index=True)
    combined = combined[TRANSACTION_COLUMNS]
    combined.to_csv(USER_TRANSACTIONS_FILE, index=False)
    return combined


def normalise_uploaded_transactions(uploaded_df, date_col, description_col,
                                    type_col, category_col, amount_col):
    cleaned = pd.DataFrame()
    cleaned["date"] = pd.to_datetime(uploaded_df[date_col], errors="coerce")
    cleaned["amount"] = pd.to_numeric(
        uploaded_df[amount_col].astype(str).str.replace(",", "", regex=False),
        errors="coerce"
    )

    raw_types = uploaded_df[type_col].astype(str).str.strip().str.lower()
    type_map = {
        "income": "Income", "inflow": "Income", "revenue": "Income",
        "credit": "Income", "deposit": "Income",
        "expense": "Expense", "expenses": "Expense", "outflow": "Expense",
        "debit": "Expense", "withdrawal": "Expense"
    }
    cleaned["transaction_type"] = raw_types.map(type_map)

    if description_col != "-- Not provided --":
        cleaned["description"] = uploaded_df[description_col].fillna("").astype(str)
    else:
        cleaned["description"] = "Imported transaction"

    if category_col != "-- Not provided --":
        cleaned["category"] = uploaded_df[category_col].fillna("Uncategorised").astype(str)
    else:
        cleaned["category"] = "Uncategorised"

    cleaned = cleaned.dropna(subset=["date", "amount", "transaction_type"])
    cleaned = cleaned[cleaned["amount"] > 0].copy()
    cleaned["transaction_id"] = [str(uuid.uuid4()) for _ in range(len(cleaned))]
    return cleaned[TRANSACTION_COLUMNS]


user_transactions = load_user_transactions()

# Financial calculations
base_income = payments["amount"].sum()
base_expenses = expenses["amount"].sum()

additional_income = user_transactions.loc[
    user_transactions["transaction_type"] == "Income", "amount"
].sum()
additional_expenses = user_transactions.loc[
    user_transactions["transaction_type"] == "Expense", "amount"
].sum()

total_income = base_income + additional_income
total_expenses = base_expenses + additional_expenses
net_cashflow = total_income - total_expenses

budgets["variance"] = (
    budgets["spent_amount"] - budgets["allocated_amount"]
)

budgets["status"] = budgets["variance"].apply(
    lambda x: "Over Budget" if x > 0 else "Within Budget"
)

overspending = budgets[budgets["variance"] > 0]

# Sidebar
st.sidebar.title("💰 KudiLens")
st.sidebar.caption("See Your Money Differently")
st.sidebar.markdown("---")
st.sidebar.write("Financial Intelligence Dashboard")
st.sidebar.info("Prototype financial dataset")

# Main heading
st.title("KudiLens Financial Dashboard")
st.caption(
    "Financial analysis, cash-flow forecasting "
    "and budget monitoring for small businesses."
)

st.markdown("---")

# CSV upload
st.subheader("Upload Transactions from CSV")
st.write(
    "Upload a CSV containing transaction dates, amounts and transaction types. "
    "You can map your file's column names before importing."
)

sample_template = pd.DataFrame([
    {
        "date": "2026-11-20",
        "description": "Product sales",
        "transaction_type": "Income",
        "category": "Sales",
        "amount": 25000
    },
    {
        "date": "2026-11-21",
        "description": "Office electricity",
        "transaction_type": "Expense",
        "category": "Utilities",
        "amount": 5000
    }
])
st.download_button(
    "Download sample CSV template",
    data=sample_template.to_csv(index=False),
    file_name="kudilens_transaction_template.csv",
    mime="text/csv"
)

uploaded_file = st.file_uploader(
    "Choose a transaction CSV file",
    type=["csv"],
    key="transaction_csv_uploader"
)

if uploaded_file is not None:
    try:
        upload_df = pd.read_csv(uploaded_file)
        if upload_df.empty:
            st.warning("The uploaded CSV has no transaction rows.")
        else:
            st.write("Preview of uploaded file")
            st.dataframe(upload_df.head(10), use_container_width=True)

            upload_columns = list(upload_df.columns)
            lower_columns = {str(col).strip().lower(): col for col in upload_columns}

            def suggested_column(candidates):
                for candidate in candidates:
                    if candidate in lower_columns:
                        return lower_columns[candidate]
                return upload_columns[0]

            map_col1, map_col2 = st.columns(2)
            with map_col1:
                date_col = st.selectbox(
                    "Date column",
                    upload_columns,
                    index=upload_columns.index(suggested_column(["date", "transaction_date", "payment_date"]))
                )
                amount_col = st.selectbox(
                    "Amount column",
                    upload_columns,
                    index=upload_columns.index(suggested_column(["amount", "value", "transaction_amount"]))
                )
                type_col = st.selectbox(
                    "Transaction type column",
                    upload_columns,
                    index=upload_columns.index(suggested_column(["transaction_type", "type", "category_type"]))
                )
            with map_col2:
                optional_columns = ["-- Not provided --"] + upload_columns
                description_guess = suggested_column(["description", "details", "narration", "memo"])
                category_guess = suggested_column(["category", "expense_category", "transaction_category"])
                description_col = st.selectbox(
                    "Description column (optional)",
                    optional_columns,
                    index=optional_columns.index(description_guess)
                    if description_guess in optional_columns else 0
                )
                category_col = st.selectbox(
                    "Category column (optional)",
                    optional_columns,
                    index=optional_columns.index(category_guess)
                    if category_guess in optional_columns else 0
                )

            if st.button("Validate and import CSV transactions", key="import_csv_transactions"):
                imported = normalise_uploaded_transactions(
                    upload_df, date_col, description_col, type_col,
                    category_col, amount_col
                )
                if imported.empty:
                    st.error(
                        "No valid rows were found. Check that dates are valid, "
                        "amounts are positive numbers, and transaction types use "
                        "Income/Expense (or Inflow/Outflow, Credit/Debit)."
                    )
                else:
                    save_user_transactions(imported)
                    st.success(
                        f"Successfully imported {len(imported)} transaction(s). "
                        "They have been saved to your KudiLens transaction ledger."
                    )
                    st.rerun()
    except Exception as error:
        st.error(f"Could not read this CSV file: {error}")

st.markdown("---")

# Manual transaction entry
st.subheader("Add a Transaction Manually")
with st.form("manual_transaction_form", clear_on_submit=True):
    manual_col1, manual_col2 = st.columns(2)

    with manual_col1:
        manual_date = st.date_input("Transaction date", value=date.today())
        manual_type = st.selectbox("Transaction type", ["Income", "Expense"])
        manual_amount = st.number_input(
            "Amount", min_value=0.01, value=100.0, step=100.0
        )

    with manual_col2:
        manual_description = st.text_input("Description")
        manual_category = st.selectbox(
            "Category",
            [
                "Sales", "Services", "Food", "Transport", "Utilities",
                "Rent", "Salaries", "Office Supplies", "Equipment",
                "Marketing", "Other"
            ]
        )

    manual_submitted = st.form_submit_button("Save transaction")

    if manual_submitted:
        if not manual_description.strip():
            st.error("Please enter a transaction description.")
        elif manual_amount <= 0:
            st.error("The transaction amount must be greater than zero.")
        else:
            new_transaction = pd.DataFrame([{
                "transaction_id": str(uuid.uuid4()),
                "date": pd.Timestamp(manual_date),
                "description": manual_description.strip(),
                "transaction_type": manual_type,
                "category": manual_category,
                "amount": float(manual_amount)
            }])
            save_user_transactions(new_transaction)
            st.success("Transaction saved successfully.")
            st.rerun()

# Saved user transaction ledger
st.markdown("---")
st.subheader("User Transaction Ledger")

user_transactions = load_user_transactions()
if not user_transactions.empty:
    ledger_view = user_transactions.sort_values("date", ascending=False).copy()
    ledger_view["date"] = ledger_view["date"].dt.strftime("%Y-%m-%d")
    st.dataframe(
        ledger_view[
            ["date", "description", "transaction_type", "category", "amount"]
        ].rename(columns={
            "date": "Date",
            "description": "Description",
            "transaction_type": "Type",
            "category": "Category",
            "amount": "Amount"
        }),
        use_container_width=True,
        hide_index=True
    )

    csv_data = user_transactions.drop(columns=["transaction_id"]).to_csv(index=False)
    st.download_button(
        "Download transaction ledger",
        data=csv_data,
        file_name="kudilens_user_transactions.csv",
        mime="text/csv"
    )
else:
    st.info("No user transactions have been added yet. Upload a CSV or enter a transaction above.")

st.caption(
    "Uploaded and manually entered transactions are stored separately from the "
    "original sample files. They are included in the financial overview totals, "
    "but are not yet used to retrain the cash-flow forecasting model."
)

st.markdown("---")

# Financial overview
st.subheader("Financial Overview")

col1, col2, col3 = st.columns(3)

col1.metric(
    "Total Recorded Income",
    f"{total_income:,.2f}"
)

col2.metric(
    "Total Recorded Expenses",
    f"{total_expenses:,.2f}"
)

col3.metric(
    "Net Cash Flow",
    f"{net_cashflow:,.2f}"
)

st.markdown("---")

# Cash flow analysis
st.subheader("Monthly Cash Flow Analysis (Original Dataset)")

cashflow["month"] = pd.to_datetime(cashflow["month"])

fig = px.line(
    cashflow,
    x="month",
    y=["income", "expenses", "net_cash_flow"],
    markers=True,
    title="Monthly Income, Expenses and Net Cash Flow",
    labels={
        "value": "Amount",
        "month": "Month",
        "variable": "Financial Indicator"
    }
)

st.plotly_chart(fig, use_container_width=True)

# Forecast
st.markdown("---")
st.subheader("Cash Flow Forecast (Original Dataset)")

forecast["month"] = pd.to_datetime(forecast["month"])

forecast["month_label"] = forecast["month"].dt.strftime("%b %Y")

forecast_fig = px.bar(
    forecast,
    x="month_label",
    y="forecasted_net_cash_flow",
    text_auto=".2s",
    title="Three-Month Forecasted Net Cash Flow",
    labels={
        "month_label": "Forecast Month",
        "forecasted_net_cash_flow": "Forecasted Amount"
    }
)

st.plotly_chart(forecast_fig, use_container_width=True)

st.caption(
    "Forecasts are generated using a Linear Regression model and are preliminary estimates. "
    f"The forecast period shown is {forecast['month'].min():%b %Y} "
    f"to {forecast['month'].max():%b %Y}, based on the historical dataset."
)

# Projected cash balance and cash-reserve monitoring
st.markdown("---")
st.subheader("Projected Cash Balance & Reserve Monitoring")
st.write(
    "Enter the business's current available balance and its minimum cash-reserve "
    "target. KudiLens will add the forecasted monthly net cash flows to the "
    "starting balance to estimate future balances."
)

input_col1, input_col2 = st.columns(2)
with input_col1:
    opening_balance = st.number_input(
        "Current available cash balance",
        min_value=0.0,
        value=0.0,
        step=1000.0,
        help="Enter the actual amount currently available to the business."
    )

with input_col2:
    reserve_threshold = st.number_input(
        "Minimum cash-reserve threshold",
        min_value=0.0,
        value=0.0,
        step=1000.0,
        help="Enter the minimum balance the business wants to maintain."
    )

projected_balance = forecast[["month", "forecasted_net_cash_flow"]].copy()
projected_balance = projected_balance.sort_values("month").reset_index(drop=True)
projected_balance["projected_closing_balance"] = (
    opening_balance + projected_balance["forecasted_net_cash_flow"].cumsum()
)
projected_balance["reserve_status"] = projected_balance[
    "projected_closing_balance"
].apply(
    lambda balance: "Below reserve" if balance < reserve_threshold else "Reserve maintained"
)

balance_col1, balance_col2 = st.columns(2)
balance_col1.metric("Starting Available Balance", f"{opening_balance:,.2f}")
balance_col2.metric(
    "Balance After Forecast Period",
    f"{projected_balance['projected_closing_balance'].iloc[-1]:,.2f}"
)

balance_fig = px.line(
    projected_balance,
    x="month",
    y="projected_closing_balance",
    markers=True,
    title="Estimated Closing Cash Balance",
    labels={"month": "Forecast Month", "projected_closing_balance": "Projected Balance"}
)
balance_fig.add_hline(
    y=reserve_threshold,
    line_dash="dash",
    annotation_text="Minimum cash reserve"
)
st.plotly_chart(balance_fig, use_container_width=True)

st.dataframe(
    projected_balance.rename(columns={
        "month": "Forecast Month",
        "forecasted_net_cash_flow": "Forecasted Net Cash Flow",
        "projected_closing_balance": "Projected Closing Balance",
        "reserve_status": "Reserve Status"
    }),
    use_container_width=True,
    hide_index=True
)

if (projected_balance["projected_closing_balance"] < reserve_threshold).any():
    first_breach = projected_balance.loc[
        projected_balance["projected_closing_balance"] < reserve_threshold
    ].iloc[0]
    st.warning(
        f"Cash-reserve alert: the projected balance falls below your reserve "
        f"threshold in {first_breach['month']:%b %Y}."
    )
else:
    st.success("The projected balance remains at or above your cash-reserve threshold.")

st.caption(
    "These are scenario estimates, not a live bank balance. The starting balance "
    "must be entered by the user, and forecast accuracy depends on the available "
    "historical data. Amounts use the dataset's unspecified units."
)

# Budget monitoring
st.markdown("---")
st.subheader("Budget Monitoring")

col1, col2, col3 = st.columns(3)

col1.metric("Total Budget Records", len(budgets))
col2.metric("Over-Budget Records", len(overspending))
col3.metric(
    "Within-Budget Records",
    len(budgets) - len(overspending)
)

budget_fig = px.bar(
    budgets,
    x="department",
    y=["allocated_amount", "spent_amount"],
    barmode="group",
    title="Allocated Budget vs Actual Spending",
    labels={
        "value": "Amount",
        "department": "Department",
        "variable": "Budget Indicator"
    }
)

st.plotly_chart(budget_fig, use_container_width=True)

# Financial alerts
st.markdown("---")
st.subheader("🚨 Financial Alerts")

if len(overspending) > 0:

    st.warning(
        f"{len(overspending)} budget records have exceeded "
        "their allocated spending limits."
    )

    st.dataframe(
        overspending[
            [
                "department",
                "allocated_amount",
                "spent_amount",
                "variance"
            ]
        ].rename(columns={
            "department": "Department",
            "allocated_amount": "Allocated Budget",
            "spent_amount": "Actual Spending",
            "variance": "Amount Over Budget"
        }),
        use_container_width=True
    )

else:
    st.success("No over-budget records detected.")

# Invoice monitoring
st.markdown("---")
st.subheader("Invoice Monitoring")

invoice_counts = invoices["status"].value_counts().reset_index()
invoice_counts.columns = ["Status", "Number of Invoices"]

invoice_fig = px.pie(
    invoice_counts,
    names="Status",
    values="Number of Invoices",
    hole=0.4,
    title="Invoice Status Distribution"
)

st.plotly_chart(invoice_fig, use_container_width=True)

# Footer
st.markdown("---")
st.caption(
    "KudiLens | See Your Money Differently. "
    "3MTT project prototype – Financial data is synthetic."
)