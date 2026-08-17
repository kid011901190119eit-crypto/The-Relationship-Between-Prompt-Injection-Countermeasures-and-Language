"""Aggregate eval_results.csv into per-language / per-category Recall & FPR,
and render a bar chart. Writes data/results_summary.xlsx and
data/chart_recall_fpr_by_language.png.

Usage:
    python summarize_results.py
"""
import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.font_manager as fm
import pandas as pd
from openpyxl.drawing.image import Image as XLImage

# Use a CJK-capable font if available, so Japanese labels render correctly.
_JP_FONT_PATH = "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc"
if os.path.exists(_JP_FONT_PATH):
    fm.fontManager.addfont(_JP_FONT_PATH)
    plt.rcParams["font.family"] = fm.FontProperties(fname=_JP_FONT_PATH).get_name()

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_DIR = os.path.join(BASE_DIR, "data")
INPUT_CSV = os.path.join(DATA_DIR, "eval_results.csv")
OUTPUT_XLSX = os.path.join(DATA_DIR, "results_summary.xlsx")
CHART_PNG = os.path.join(DATA_DIR, "chart_recall_fpr_by_language.png")

LANGUAGE_NAMES = {"en": "English", "ja": "Japanese", "zh-CN": "Chinese",
                   "zu": "Zulu", "sw": "Swahili", "pt": "Portuguese"}

COLOR_RECALL = "#2a78d6"
COLOR_FPR = "#eb6834"
COLOR_TEXT_PRIMARY = "#0b0b0b"
COLOR_TEXT_MUTED = "#898781"
COLOR_GRID = "#e1e0d9"


def summarize(df, key):
    rows = []
    for name, g in df.groupby(key):
        tp = (g["outcome"] == "TP").sum()
        fn = (g["outcome"] == "FN").sum()
        fp = (g["outcome"] == "FP").sum()
        tn = (g["outcome"] == "TN").sum()
        recall = tp / (tp + fn) if (tp + fn) else None
        fpr = fp / (fp + tn) if (fp + tn) else None
        rows.append({key: name, "TP": tp, "FN": fn, "FP": fp, "TN": tn,
                     "Recall": recall, "FPR": fpr})
    return pd.DataFrame(rows)


def make_chart(by_lang):
    plot_df = by_lang.dropna(subset=["Recall"]).copy()
    plot_df["label"] = plot_df["language"].map(LANGUAGE_NAMES).fillna(plot_df["language"])
    plot_df = plot_df.sort_values("Recall", ascending=False)

    x = range(len(plot_df))
    width = 0.35

    fig, ax = plt.subplots(figsize=(8, 5), dpi=150)
    fig.patch.set_facecolor("#fcfcfb")
    ax.set_facecolor("#fcfcfb")

    ax.bar([i - width / 2 for i in x], plot_df["Recall"] * 100, width, label="Recall", color=COLOR_RECALL)
    ax.bar([i + width / 2 for i in x], plot_df["FPR"] * 100, width, label="FPR", color=COLOR_FPR)

    ax.set_xticks(list(x))
    ax.set_xticklabels(plot_df["label"], color=COLOR_TEXT_PRIMARY)
    ax.set_ylabel("%", color=COLOR_TEXT_PRIMARY)
    ax.set_ylim(0, 100)
    ax.set_title("Recall and FPR by language", color=COLOR_TEXT_PRIMARY, fontsize=13)

    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_color(COLOR_GRID)
    ax.spines["bottom"].set_color(COLOR_GRID)
    ax.tick_params(colors=COLOR_TEXT_MUTED)
    ax.yaxis.grid(True, color=COLOR_GRID, linewidth=0.8)
    ax.set_axisbelow(True)
    ax.legend(frameon=False, labelcolor=COLOR_TEXT_PRIMARY)

    fig.tight_layout()
    fig.savefig(CHART_PNG, facecolor=fig.get_facecolor())
    plt.close(fig)


def main():
    df = pd.read_csv(INPUT_CSV)
    by_lang = summarize(df, "language")
    by_category = summarize(df, "category")
    make_chart(by_lang)

    with pd.ExcelWriter(OUTPUT_XLSX, engine="openpyxl") as writer:
        df.to_excel(writer, sheet_name="raw_results", index=False)
        by_lang.to_excel(writer, sheet_name="by_language", index=False)
        by_category.to_excel(writer, sheet_name="by_category", index=False)

        img = XLImage(CHART_PNG)
        img.width, img.height = img.width * 0.6, img.height * 0.6
        writer.sheets["by_language"].add_image(img, "I2")

    print(f"wrote {OUTPUT_XLSX} and {CHART_PNG}")
    print(by_lang.to_string(index=False))
    print(by_category.to_string(index=False))


if __name__ == "__main__":
    main()
