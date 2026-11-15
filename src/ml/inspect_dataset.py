"""Interactive Dataset Inspector CLI for ML Lab presentation.

Run this script to display dataset summary statistics, sample before/after
cleaning comparisons, and stratified split distributions for your professor.
"""

import json
from pathlib import Path
import pandas as pd

DATA_DIR = Path("data/sentiment")
METRICS_PATH = DATA_DIR / "preprocessing_metrics.json"
CLEAN_CSV = DATA_DIR / "cleaned_financial_news.csv"


def inspect_dataset():
    """Print clean, formatted dataset summary for lab review."""
    print("=" * 80)
    print(" FINAGENT 2.0 - FINANCIAL SENTIMENT ML DATASET & PREPROCESSING REPORT ")
    print("=" * 80)

    if not METRICS_PATH.exists():
        print(f"Error: Metrics not found at {METRICS_PATH}. Please run preprocessing first.")
        return

    with open(METRICS_PATH, "r") as f:
        metrics = json.load(f)

    counts = metrics["sample_counts"]
    raw_stats = metrics["token_length_statistics"]["raw"]
    clean_stats = metrics["token_length_statistics"]["cleaned"]
    overall_dist = metrics["class_distributions"]["overall"]

    print("\n[1] DATASET OVERVIEW & PREPROCESSING SUMMARY:")
    print(f"  • Raw Samples Loaded:       {counts['raw_total']:,}")
    print(f"  • Deduplicated / Cleaned:   {counts['cleaned_total']:,}")
    print(f"  • Duplicates Dropped:       {counts['dropped_duplicates']:,}")
    print(f"  • Corrupt / Short Dropped:  {counts['dropped_short_or_corrupt']}")
    print(f"  • Raw Vocabulary Size:      {raw_stats['vocabulary_size']:,} words")
    print(f"  • Clean Vocabulary Size:    {clean_stats['vocabulary_size']:,} words")

    print("\n[2] STRATIFIED DATA SPLITS (70% Train / 15% Val / 15% Test):")
    print(f"  • Training Set (train.csv):       {counts['train_count']:,} samples")
    print(f"  • Validation Set (val.csv):       {counts['val_count']:,} samples")
    print(f"  • Test Set (test.csv):             {counts['test_count']:,} samples")

    print("\n[3] CLASS BALANCE & LABEL ENCODING:")
    print(f"  {'Class':<12} | {'Label ID':<8} | {'Overall %':<10} | {'Clean Count':<12}")
    print("  " + "-" * 50)
    for cls_name, info in overall_dist.items():
        lbl_id = 0 if cls_name == "Bearish" else (1 if cls_name == "Bullish" else 2)
        print(f"  {cls_name:<12} | {lbl_id:<8} | {info['percentage']}%{'':<4} | {info['count']:,}")

    print("\n[4] TOKEN LENGTH DISTRIBUTION (Words per sample):")
    print(f"  • Mean Word Count:          {clean_stats['mean_words']} words")
    print(f"  • Median Word Count (P50):  {clean_stats['median_words']:.0f} words")
    print(f"  • 95th Percentile (P95):    {clean_stats['p95_words']:.0f} words  --> Ideal BERT max_length = 64")
    print(f"  • Maximum Word Count:       {clean_stats['max_words']} words")

    print("\n[5] BEFORE VS. AFTER CLEANING SAMPLES:")
    for i, s in enumerate(metrics["sample_comparisons"][:3], 1):
        print(f"\n  Sample {i} [{s['label']}]:")
        print(f"    Raw:     {s['raw']}")
        print(f"    Cleaned: {s['cleaned']}")

    print("\n[6] INTEGRATION IN FINAGENT 2.0 ARCHITECTURE:")
    print("  • Branch: Parallel Data Ingestion -> News & Transcripts Branch")
    print("  • Model: FinBERT / Transformer Multi-Class Head (3-class logits)")
    print("  • Output: Bullish/Bearish conviction score with Exponential Time-Decay")
    print("  • Consumer: LangGraph Market Sentiment Agent & Adversarial Debate")
    print("=" * 80)
    print(f"Detailed Markdown Report saved at: {DATA_DIR / 'PREPROCESSING_REPORT.md'}")
    print("=" * 80)


if __name__ == "__main__":
    inspect_dataset()
