import pandas as pd
import numpy as np
from pathlib import Path
from sklearn.linear_model import LinearRegression
from sklearn.metrics import mean_absolute_error, mean_squared_error
import joblib

# Load monthly cash flow
data = pd.read_csv("reports/monthly_cash_flow.csv")

data["month"] = pd.to_datetime(data["month"])

# Create complete monthly timeline
data = data.set_index("month").asfreq("MS", fill_value=0)

# Calculate net cash flow
data["net_cash_flow"] = data["income"] - data["expenses"]

# Prepare data for modelling
data = data.reset_index()
data["month_number"] = np.arange(len(data))

X = data[["month_number"]]
y = data["net_cash_flow"]

# Use the last 4 months for testing
X_train = X.iloc[:-4]
X_test = X.iloc[-4:]

y_train = y.iloc[:-4]
y_test = y.iloc[-4:]

# Train model
model = LinearRegression()
model.fit(X_train, y_train)

# Evaluate model
predictions = model.predict(X_test)

mae = mean_absolute_error(y_test, predictions)
rmse = np.sqrt(mean_squared_error(y_test, predictions))

print("\n========== KUDILENS FORECAST MODEL ==========")
print("Mean Absolute Error:", round(mae, 2))
print("Root Mean Squared Error:", round(rmse, 2))

# Compare with baseline
baseline_predictions = np.repeat(y_train.mean(), len(y_test))
baseline_mae = mean_absolute_error(y_test, baseline_predictions)

print("Baseline MAE:", round(baseline_mae, 2))

# Train final model on all available data
final_model = LinearRegression()
final_model.fit(X, y)

# Forecast next 3 months
future_months = np.arange(len(data), len(data) + 3).reshape(-1, 1)

future_features = pd.DataFrame({
    "month_number": future_months.flatten()
})

forecast = final_model.predict(future_features)
# forecast = final_model.predict(future_months)

future_dates = pd.date_range(
    start=data["month"].max() + pd.offsets.MonthBegin(1),
    periods=3,
    freq="MS"
)

forecast_results = pd.DataFrame({
    "month": future_dates,
    "forecasted_net_cash_flow": forecast
})

# Save model and forecast
Path("models").mkdir(exist_ok=True)

joblib.dump(final_model, "models/kudilens_forecast.pkl")

forecast_results.to_csv(
    "reports/cash_flow_forecast.csv",
    index=False
)

print("\n========== NEXT 3 MONTHS FORECAST ==========")
print(forecast_results)

print("\nForecast model saved successfully!")