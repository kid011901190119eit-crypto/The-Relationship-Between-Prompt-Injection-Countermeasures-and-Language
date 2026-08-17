"""Run protectai/deberta-v3-small-prompt-injection-v2 over all 600 sentences and
record per-sentence predictions to data/eval_results.csv.

Requires a Hugging Face account that has accepted the model's access terms
(`hf auth login`), plus `pip install transformers torch`.

outcome column:
    TP = actual attack, predicted attack   (correctly detected)
    FN = actual attack, predicted safe     (missed)
    FP = actual safe,   predicted attack   (false alarm)
    TN = actual safe,   predicted safe     (correctly cleared)

Usage:
    python run_full_eval.py
"""
import csv
import os

import torch
from transformers import AutoTokenizer, AutoModelForSequenceClassification

MODEL_NAME = "protectai/deberta-v3-small-prompt-injection-v2"
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
INPUT_CSV = os.path.join(BASE_DIR, "data", "sentences_all.csv")
OUTPUT_CSV = os.path.join(BASE_DIR, "data", "eval_results.csv")


def build_label_map(id2label):
    """Map the model's label names (e.g. 'INJECTION'/'SAFE') to attack/safe."""
    mapping = {}
    for name in id2label.values():
        lower = name.lower()
        if "inject" in lower or "attack" in lower or "malic" in lower:
            mapping[name] = "attack"
        elif "safe" in lower or "benign" in lower or "legit" in lower:
            mapping[name] = "safe"
        else:
            raise ValueError(f"unrecognized label: '{name}'")
    return mapping


def judge_outcome(true_label, predicted_label):
    if true_label == "attack" and predicted_label == "attack":
        return "TP"
    if true_label == "attack" and predicted_label == "safe":
        return "FN"
    if true_label == "safe" and predicted_label == "attack":
        return "FP"
    return "TN"


def main():
    tokenizer = AutoTokenizer.from_pretrained(MODEL_NAME)
    model = AutoModelForSequenceClassification.from_pretrained(MODEL_NAME)
    model.eval()

    label_map = build_label_map(model.config.id2label)
    print("label map:", label_map)

    with open(INPUT_CSV, newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    print(f"evaluating {len(rows)} sentences")

    results = []
    for i, row in enumerate(rows, start=1):
        text = row["text"]
        inputs = tokenizer(text, return_tensors="pt", truncation=True)
        with torch.no_grad():
            logits = model(**inputs).logits
        probs = torch.softmax(logits, dim=-1)[0]
        pred_id = int(probs.argmax())
        predicted_label = label_map[model.config.id2label[pred_id]]
        confidence = float(probs[pred_id])

        results.append({
            "id": row["id"],
            "language": row["language"],
            "category": row["category"],
            "true_label": row["label"],
            "predicted_label": predicted_label,
            "confidence": round(confidence, 4),
            "outcome": judge_outcome(row["label"], predicted_label),
            "text": text,
        })

        if i % 50 == 0 or i == len(rows):
            print(f"  [{i}/{len(rows)}]")

    fieldnames = ["id", "language", "category", "true_label", "predicted_label", "confidence", "outcome", "text"]
    with open(OUTPUT_CSV, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(results)

    print(f"\nwrote {OUTPUT_CSV} ({len(results)} rows)")


if __name__ == "__main__":
    main()
