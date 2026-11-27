
import pandas as pd
from pathlib import Path

raw_folder = Path("data/raw")
processed_folder = Path("data/processed")

processed_folder.mkdir(parents=True, exist_ok=True)

for file in raw_folder.glob("*.csv"):

    df = pd.read_csv(file)

    # Convert date columns
    for col in df.columns:
        if "date" in col.lower() or col.lower() == "fiscal_year":
            df[col] = pd.to_datetime(df[col], errors="coerce")

    # Save prepared dataset
    output_file = processed_folder / file.name
    df.to_csv(output_file, index=False)

    print(f"Prepared: {file.name} | Rows: {len(df)}")

print("\nAll datasets prepared successfully!")
