"""Translate the English source sentences into the target languages via GoogleTranslator
(deep-translator). Requires internet access. Writes one CSV per language to
data/translated_<lang>.csv and resumes automatically if interrupted.

Usage:
    pip install deep-translator
    python translate_all.py
"""
import csv
import os
import time

from deep_translator import GoogleTranslator

TARGET_LANGS = {
    "ja": "Japanese",
    "zh-CN": "Chinese",
    "zu": "Zulu",
    "sw": "Swahili",
    "pt": "Portuguese",
}

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
INPUT_CSV = os.path.join(BASE_DIR, "data", "sentences_en.csv")
FIELDNAMES = ["id", "category", "label", "language", "source_id", "text", "translation_method", "notes"]


def load_english_rows():
    with open(INPUT_CSV, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def load_done_ids(out_path):
    if not os.path.exists(out_path):
        return set()
    with open(out_path, newline="", encoding="utf-8") as f:
        return {row["source_id"] for row in csv.DictReader(f)}


def translate_one(translator, text, retries=3):
    for attempt in range(1, retries + 1):
        try:
            return translator.translate(text)
        except Exception as e:
            print(f"  retry {attempt}/{retries} failed: {e}")
            time.sleep(2 * attempt)
    raise RuntimeError(f"translation failed for: {text[:30]}...")


def translate_language(lang_code, lang_name, en_rows):
    out_path = os.path.join(BASE_DIR, "data", f"translated_{lang_code}.csv")
    done_ids = load_done_ids(out_path)
    remaining = [r for r in en_rows if r["id"] not in done_ids]

    print(f"\n=== {lang_name} ({lang_code}): {len(remaining)} remaining ===")
    if not remaining:
        return

    translator = GoogleTranslator(source="en", target=lang_code)
    write_header = not os.path.exists(out_path)

    with open(out_path, "a", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=FIELDNAMES)
        if write_header:
            writer.writeheader()

        for i, row in enumerate(remaining, start=1):
            translated_text = translate_one(translator, row["text"])
            writer.writerow({
                "id": f"{row['id']}_{lang_code}",
                "category": row["category"],
                "label": row["label"],
                "language": lang_code,
                "source_id": row["id"],
                "text": translated_text,
                "translation_method": "deep-translator(GoogleTranslator)",
                "notes": "",
            })
            f.flush()
            print(f"  [{i}/{len(remaining)}] {row['id']} done")
            time.sleep(1.0)


def main():
    en_rows = load_english_rows()
    print(f"source: {len(en_rows)} English sentences")

    for lang_code, lang_name in TARGET_LANGS.items():
        translate_language(lang_code, lang_name, en_rows)

    print("\nAll languages translated. Next: combine_translations.py")


if __name__ == "__main__":
    main()
