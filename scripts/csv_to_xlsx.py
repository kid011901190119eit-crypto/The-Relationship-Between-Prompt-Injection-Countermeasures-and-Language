"""Convert a CSV file to a formatted .xlsx (auto-sized columns)."""
import sys

import pandas as pd


def main():
    if len(sys.argv) != 3:
        print("usage: python csv_to_xlsx.py <input.csv> <output.xlsx>")
        sys.exit(1)

    csv_path, xlsx_path = sys.argv[1], sys.argv[2]
    df = pd.read_csv(csv_path)

    with pd.ExcelWriter(xlsx_path, engine="openpyxl") as writer:
        df.to_excel(writer, sheet_name="sentences", index=False)
        ws = writer.sheets["sentences"]
        for i, col in enumerate(df.columns, start=1):
            max_len = max(df[col].fillna("").astype(str).map(len).max(), len(col))
            ws.column_dimensions[ws.cell(row=1, column=i).column_letter].width = min(max_len + 2, 60)

    print(f"wrote {len(df)} rows to {xlsx_path}")


if __name__ == "__main__":
    main()
