import numpy as np
import pandas as pd

rng = np.random.default_rng(42)
N = 3000

# --- Reference lists ---
transaction_types = ["ATM Withdrawal", "POS Purchase", "Online Transfer", "Wire Transfer", "Bill Payment", "Mobile Deposit"]
transaction_type_weights = [0.18, 0.30, 0.20, 0.07, 0.15, 0.10]

account_types = ["Savings", "Checking", "Credit Card", "Loan"]
account_type_weights = [0.32, 0.38, 0.24, 0.06]

merchant_categories = ["Grocery", "Electronics", "Travel", "Utilities", "Entertainment",
                       "Restaurants", "Healthcare", "Online Retail", "Fuel", "Jewelry"]
merchant_weights = [0.16, 0.10, 0.06, 0.12, 0.09, 0.14, 0.08, 0.15, 0.07, 0.03]

channels = ["Mobile App", "Web Banking", "Branch", "ATM", "POS Terminal"]
channel_weights = [0.32, 0.20, 0.10, 0.18, 0.20]

device_types = ["Android", "iOS", "Windows Desktop", "macOS Desktop", "POS Terminal", "Unknown Device"]
device_weights = [0.28, 0.24, 0.16, 0.10, 0.16, 0.06]

locations = ["New York, NY", "Los Angeles, CA", "Chicago, IL", "Houston, TX", "Phoenix, AZ",
             "Philadelphia, PA", "San Antonio, TX", "San Diego, CA", "Dallas, TX", "Austin, TX",
             "Miami, FL", "Seattle, WA", "Denver, CO", "Boston, MA", "Atlanta, GA"]

# --- Base columns ---
transaction_ids = [f"TXN{100000 + i}" for i in range(N)]
customer_ids = [f"CUST{rng.integers(10000, 20000)}" for _ in range(N)]

start_date = pd.Timestamp("2025-08-01")
end_date = pd.Timestamp("2026-08-01")
date_range_days = (end_date - start_date).days
transaction_dates = start_date + pd.to_timedelta(rng.integers(0, date_range_days, N), unit="D")

transaction_hours = rng.integers(0, 24, N)

transaction_amounts = np.round(rng.gamma(shape=2.0, scale=180, size=N) + 5, 2)
transaction_amounts = np.clip(transaction_amounts, 5, 15000)

transaction_type = rng.choice(transaction_types, N, p=transaction_type_weights)
account_type = rng.choice(account_types, N, p=account_type_weights)
merchant_category = rng.choice(merchant_categories, N, p=merchant_weights)
channel = rng.choice(channels, N, p=channel_weights)
device_type = rng.choice(device_types, N, p=device_weights)
customer_age = rng.integers(18, 80, N)
customer_location = rng.choice(locations, N)

ip_risk_score = np.clip(rng.normal(30, 20, N), 0, 100).round(1)

# --- Fraud probability model (drives Is_Fraud realistically) ---
risk_score = np.zeros(N)
risk_score += (ip_risk_score / 100) * 40
risk_score += np.where(transaction_hours.astype(int) <= 5, 15, 0)
risk_score += np.where(np.isin(channel, ["Web Banking", "Mobile App"]), 8, 0)
risk_score += np.where(device_type == "Unknown Device", 20, 0)
risk_score += np.where(transaction_amounts > 5000, 15, np.where(transaction_amounts > 2000, 7, 0))
risk_score += np.where(np.isin(transaction_type, ["Wire Transfer", "Online Transfer"]), 10, 0)
risk_score += rng.normal(0, 8, N)  # noise
risk_score = np.clip(risk_score, 0, 100)

fraud_prob = 1 / (1 + np.exp(-(risk_score - 62) / 8))
is_fraud = (rng.random(N) < fraud_prob).astype(int)

low_cut, high_cut = np.quantile(risk_score, [0.65, 0.90])
risk_level = pd.cut(risk_score, bins=[-1, low_cut, high_cut, 101], labels=["Low", "Medium", "High"])

df = pd.DataFrame({
    "Transaction_ID": transaction_ids,
    "Customer_ID": customer_ids,
    "Transaction_Date": transaction_dates,
    "Transaction_Hour": transaction_hours,
    "Transaction_Amount": transaction_amounts,
    "Transaction_Type": transaction_type,
    "Account_Type": account_type,
    "Merchant_Category": merchant_category,
    "Channel": channel,
    "Device_Type": device_type,
    "Customer_Age": customer_age,
    "Customer_Location": customer_location,
    "IP_Risk_Score": ip_risk_score,
    "Risk_Level": risk_level.astype(str),
    "Is_Fraud": is_fraud,
})

df = df.sort_values("Transaction_Date").reset_index(drop=True)

out_path = "/home/labuser/Desktop/Bank Risk Analysis/Banking_Fraud_Risk_Dashboard_Data.xlsx"
with pd.ExcelWriter(out_path, engine="openpyxl") as writer:
    df.to_excel(writer, sheet_name="Fraud_Risk_Data", index=False)

    # Auto-fit-ish column widths
    ws = writer.sheets["Fraud_Risk_Data"]
    for i, col in enumerate(df.columns, start=1):
        max_len = max(df[col].astype(str).map(len).max(), len(col)) + 2
        ws.column_dimensions[ws.cell(row=1, column=i).column_letter].width = min(max_len, 28)

print("Rows:", len(df), "Columns:", len(df.columns))
print("Fraud rate: {:.2%}".format(df["Is_Fraud"].mean()))
print(df["Risk_Level"].value_counts())
print("Saved to:", out_path)
