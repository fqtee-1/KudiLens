
import pandas as pd
from pathlib import Path

# Project folders
data_folder = Path("data/processed")
output_folder = Path("reports")
output_folder.mkdir(exist_ok=True)

# Load datasets
payments = pd.read_csv(data_folder / "payments.csv")
expenses = pd.read_csv(data_folder / "employee_expenses.csv")
budgets = pd.read_csv(data_folder / "budgets.csv")
invoices = pd.read_csv(data_folder / "invoices.csv")

# Convert dates
payments["payment_date"] = pd.to_datetime(payments["payment_date"])
expenses["expense_date"] = pd.to_datetime(expenses["expense_date"])
budgets["fiscal_year"] = pd.to_datetime(budgets["fiscal_year"])

# 1. Financial summary
total_income = payments["amount"].sum()
total_expenses = expenses["amount"].sum()
net_cash_flow = total_income - total_expenses

print("\n========== KUDILENS FINANCIAL SUMMARY ==========")
print(f"Total recorded payments: {total_income:,.2f}")
print(f"Total employee expenses: {total_expenses:,.2f}")
print(f"Net cash flow: {net_cash_flow:,.2f}")

# 2. Monthly income
monthly_income = (
    payments.groupby(payments["payment_date"].dt.to_period("M"))["amount"]
    .sum()
)

# 3. Monthly expenses
monthly_expenses = (
    expenses.groupby(expenses["expense_date"].dt.to_period("M"))["amount"]
    .sum()
)

# Combine monthly records
cash_flow = pd.concat(
    [
        monthly_income.rename("income"),
        monthly_expenses.rename("expenses")
    ],
    axis=1
).fillna(0)

cash_flow["net_cash_flow"] = (
    cash_flow["income"] - cash_flow["expenses"]
)

cash_flow.index.name = "month"

print("\n========== MONTHLY CASH FLOW ==========")
print(cash_flow)

# 4. Budget monitoring
budgets["budget_variance"] = (
    budgets["spent_amount"] - budgets["allocated_amount"]
)

budgets["budget_status"] = budgets["budget_variance"].apply(
    lambda x: "OVER BUDGET" if x > 0 else "WITHIN BUDGET"
)

overspending = budgets[
    budgets["budget_status"] == "OVER BUDGET"
]

print("\n========== BUDGET MONITORING ==========")
print("Total budget records:", len(budgets))
print("Over-budget records:", len(overspending))

print("\nOver-budget details:")
print(
    overspending[
        [
            "department",
            "allocated_amount",
            "spent_amount",
            "budget_variance"
        ]
    ]
)

# 5. Invoice monitoring
print("\n========== INVOICE MONITORING ==========")
print(invoices["status"].value_counts())

# Save analysis results
cash_flow.to_csv(output_folder / "monthly_cash_flow.csv")
budgets.to_csv(output_folder / "budget_analysis.csv")
overspending.to_csv(output_folder / "overspending_alerts.csv", index=False)

print("\nAnalysis completed successfully!")
print("Results saved in the reports folder.")
