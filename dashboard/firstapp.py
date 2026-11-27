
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
    title="Forecasted Net Cash Flow – Next Three Months",
    labels={
        "month_label": "Forecast Month",
        "forecasted_net_cash_flow": "Forecasted Amount"
    }
)

st.plotly_chart(forecast_fig, use_container_width=True)

st.caption(
    "Forecasts are generated using a Linear Regression model "
    "and represent preliminary estimates based on historical data."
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


