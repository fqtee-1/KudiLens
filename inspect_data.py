
import pandas as pd
from pathlib import Path

# Location of our raw datasets
data_folder = Path("data/raw")

# Find all CSV files
csv_files = list(data_folder.glob("*.csv"))

print(f"Found {len(csv_files)} CSV files.")

for file in csv_files:
    print("\n" + "=" * 60)
    print(f"FILE: {file.name}")
    print("=" * 60)

    try:
        df = pd.read_csv(file)
        print(df.dtypes)
        print("Shape:", df.shape)
        print("\nColumns:")
        print(df.columns.tolist())
        
        print("\nFirst 5 rows:")
        print(df.head())
        
        print("\nMissing values:")
        print(df.isnull().sum())

        # Identify columns that may contain dates
        date_columns = [
            col for col in df.columns
            if "date" in col.lower() or col.lower() == "fiscal_year"
        ]
        # Convert date columns
        for col in date_columns:
            df[col] = pd.to_datetime(
                df[col], errors="coerce")
            print(f"\nDate column: {col}")
            print("Earliest date:", df[col].min())
            print("Latest date:", df[col].max())
            print("Invalid or missing dates:", df[col].isna().sum())

    except Exception as error:
          print("Error reading file:", error)
      
print("\nDataset inspection completed.")
      