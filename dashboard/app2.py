import streamlit as st
import pandas as pd
import plotly.express as px
from pathlib import Path

# Project paths
BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data" / "processed"
REPORT_DIR = BASE_DIR / "reports"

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

# Financial calculations
total_income = payments["amount"].sum()
total_expenses = expenses["amount"].sum()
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

# Financial overview
st.subheader("Financial Overview")

col1, col2, col3 = st.columns(3)

col1.metric(
    "Total Recorded Payments",
    f"{total_income:,.2f}"
)

col2.metric(
    "Total Employee Expenses",
    f"{total_expenses:,.2f}"
)

col3.metric(
    "Net Cash Flow",
    f"{net_cashflow:,.2f}"
)

st.markdown("---")

# Cash flow analysis
st.subheader("Monthly Cash Flow Analysis")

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
st.subheader("Cash Flow Forecast")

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
