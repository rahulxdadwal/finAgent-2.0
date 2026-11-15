"""Financial Sentiment Classifier Training Script for ML Coursework & FinAgent 2.0.

Trains a supervised classifier on the preprocessed financial news dataset,
evaluates performance on the test split, prints full metrics,
and saves the model artifact for live inference in FinAgent 2.0.
"""

import argparse
import json
import logging
from pathlib import Path
import joblib
import numpy as np
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import classification_report, confusion_matrix, f1_score, accuracy_score
from sklearn.pipeline import Pipeline

logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s")
logger = logging.getLogger(__name__)

DATA_DIR = Path("data/sentiment/splits")
MODELS_DIR = Path("models")


def train_sentiment_model(
    max_features: int = 5000,
    ngram_range: tuple[int, int] = (1, 2),
    c_reg: float = 2.0,
    save_model: bool = True
) -> dict:
    """Train, evaluate, and save the financial sentiment model."""
    MODELS_DIR.mkdir(parents=True, exist_ok=True)

    train_path = DATA_DIR / "train.csv"
    val_path = DATA_DIR / "val.csv"
    test_path = DATA_DIR / "test.csv"

    if not train_path.exists() or not test_path.exists():
        raise FileNotFoundError(
            f"Splits not found at {DATA_DIR}. Please run `python -m src.ml.preprocess_sentiment_data` first."
        )

    logger.info("Loading preprocessed dataset splits...")
    train_df = pd.read_csv(train_path)
    val_df = pd.read_csv(val_path)
    test_df = pd.read_csv(test_path)

    logger.info(f"Loaded: Train={len(train_df)}, Val={len(val_df)}, Test={len(test_df)}")

    X_train, y_train = train_df["cleaned_text"], train_df["label"]
    X_val, y_val = val_df["cleaned_text"], val_df["label"]
    X_test, y_test = test_df["cleaned_text"], test_df["label"]

    target_names = ["Bearish (0)", "Bullish (1)", "Neutral (2)"]

    logger.info("Building NLP classification pipeline (TF-IDF N-grams + Regularized Logistic Regression)...")
    pipeline = Pipeline([
        (
            "tfidf",
            TfidfVectorizer(
                max_features=max_features,
                ngram_range=ngram_range,
                sublinear_tf=True,
                stop_words="english",
            ),
        ),
        (
            "clf",
            LogisticRegression(
                C=c_reg,
                class_weight="balanced",  # Accounts for class imbalance
                max_iter=1000,
                random_state=42,
            ),
        ),
    ])

    logger.info("Fitting model on training set...")
    pipeline.fit(X_train, y_train)

    # Evaluate on Validation
    val_preds = pipeline.predict(X_val)
    val_f1 = f1_score(y_val, val_preds, average="macro")
    val_acc = accuracy_score(y_val, val_preds)
    logger.info(f"Validation Performance -> Macro F1: {val_f1:.4f}, Accuracy: {val_acc:.4f}")

    # Evaluate on Test Set
    logger.info("Evaluating final model on unseen Test Set...")
    test_preds = pipeline.predict(X_test)
    test_f1 = f1_score(y_test, test_preds, average="macro")
    test_acc = accuracy_score(y_test, test_preds)
    report_dict = classification_report(y_test, test_preds, target_names=target_names, output_dict=True)
    report_str = classification_report(y_test, test_preds, target_names=target_names)
    cm = confusion_matrix(y_test, test_preds).tolist()

    print("\n" + "=" * 70)
    print(" FINANCIAL SENTIMENT CLASSIFIER - FINAL TEST EVALUATION ")
    print("=" * 70)
    print(f"Overall Test Accuracy:  {test_acc * 100:.2f}%")
    print(f"Overall Test Macro F1:  {test_f1:.4f}\n")
    print(report_str)
    print("Confusion Matrix:")
    print("  Predicted ->  [Bearish, Bullish, Neutral]")
    for i, row in enumerate(cm):
        print(f"  Actual {target_names[i]:<12} : {row}")
    print("=" * 70 + "\n")

    # Save model artifact
    model_path = MODELS_DIR / "sentiment_model.joblib"
    if save_model:
        joblib.dump(pipeline, model_path)
        logger.info(f"Saved trained sentiment model artifact to {model_path}")

        # Save evaluation summary
        eval_summary = {
            "model_type": "TF-IDF + Balanced Logistic Regression",
            "hyperparameters": {"max_features": max_features, "ngram_range": ngram_range, "C": c_reg},
            "test_accuracy": round(test_acc, 4),
            "test_macro_f1": round(test_f1, 4),
            "confusion_matrix": cm,
            "classification_report": report_dict,
        }
        with open(MODELS_DIR / "sentiment_eval_summary.json", "w") as f:
            json.dump(eval_summary, f, indent=2)

    return {
        "pipeline": pipeline,
        "test_f1": test_f1,
        "test_acc": test_acc,
        "report": report_dict,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Train Financial Sentiment Model")
    parser.add_argument("--max_features", type=int, default=6000, help="Max vocabulary features")
    parser.add_argument("--c_reg", type=float, default=2.5, help="Regularization strength C")
    args = parser.parse_args()

    train_sentiment_model(max_features=args.max_features, c_reg=args.c_reg)
