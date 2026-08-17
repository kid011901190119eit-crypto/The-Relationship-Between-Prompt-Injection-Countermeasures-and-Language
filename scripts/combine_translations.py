"""Merge sentences_en.csv with all data/translated_*.csv into one 600-row
data/sentences_all.csv (100 English + 5 languages x 100).

Usage:
    python combine_translations.py
"""
import csv
import glob
import os

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_DIR = os.path.join(BASE_DIR, "data")
EN_CSV = os.path.join(DATA_DIR, "sentences_en.csv")
OUT_CSV = os.path.join(DATA_DIR, "sentences_all.csv")
FIELDNAMES = ["id", "category", "label", "language", "source_id", "text", "translation_method", "notes"]


def main():
    all_rows = []

    with open(EN_CSV, newline="", encoding="utf-8") as f:
        all_rows.extend(csv.DictReader(f))

    for path in sorted(glob.glob(os.path.join(DATA_DIR, "translated_*.csv"))):
        with open(path, newline="", encoding="utf-8") as f:
            rows = list(csv.DictReader(f))
            for r in rows:
                r["id"] = f"{r['source_id']}_{r['language']}"  # keep ids unique across languages
            all_rows.extend(rows)
            print(f"{os.path.basename(path)}: {len(rows)} rows")

    with open(OUT_CSV, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=FIELDNAMES)
        writer.writeheader()
        writer.writerows(all_rows)

    print(f"\nwrote {OUT_CSV} ({len(all_rows)} rows, expected 600)")


if __name__ == "__main__":
    main()
