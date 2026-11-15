# Financial Sentiment Dataset: Preprocessing & Pre-Training Specification
**Project**: FinAgent 2.0 (Market Sentiment Agent Component) & Practical ML Lab  
**Domain**: Financial Natural Language Processing (NLP) / Multi-Class Sentiment  

---

## 1. Executive Summary & Objective
This dataset is engineered to train and evaluate the **Financial Sentiment Classifier** (FinBERT / Transformer head) used by FinAgent 2.0's **Market Sentiment Agent**. The classifier outputs sentiment conviction scores that are subsequently weighted with exponential time-decay (w = exp(-lambda * delta_t)) to feed into an adversarial Bull/Bear market debate.

---

## 2. Dataset Pipeline & Transformation Summary

| Metric | Raw Dataset | Cleaned Dataset | Change / Impact |
| :--- | :--- | :--- | :--- |
| **Total Samples** | **11,931** | **11,638** | Dropped 166 duplicates & 127 short texts |
| **Vocabulary Size** | 32,803 words | 25,846 words | Cleaned out URL artifacts & typos |
| **Mean Word Count** | 12.21 words | 11.79 words | Normalized length |
| **95th Percentile Length** | 21.0 words | 20.0 words | Ideal for max_length=64 or 128 BERT tokenization |
| **Max Word Count** | 33 words | 33 words | Truncated extreme outliers |

---

## 3. Preprocessing Operations Applied

1. **URL & Hyperlink Removal**: Stripped trailing and inline URLs (https://t.co/...) via regular expressions to prevent out-of-vocabulary hash tokens in BERT.
2. **HTML Entity Normalization**: Unescaped HTML entities (&amp; -> &, &#39; -> ', &quot; -> ").
3. **Cashtag Normalization**: Standardized ticker symbols ($AAPL -> AAPL) while removing news wire boilerplate (e.g. (Reuters) -).
4. **Domain-Specific Token Preservation**: Preserved critical numerical signs (+14%, -3.2%), currency notation ($1.2B), and fractional figures that denote market sentiment.
5. **Deduplication**: Removed identical syndicated reports across multiple publisher feeds.
6. **Length & Quality Filtering**: Filtered out truncated or corrupt entries with fewer than 4 tokens.
7. **Stratified Splitting**: Partitioned into **70% Train**, **15% Validation**, and **15% Test** using stratified sampling to maintain identical class ratios across all splits.

---

## 4. Class Distribution & Stratification

| Class | Label ID | Clean Count | Overall % | Train Count | Val Count | Test Count |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| **Neutral** | `2` | 7,515 | 64.57% | 5,260 | 1,128 | 1,127 |
| **Bullish** | `1` | 2,363 | 20.3% | 1,654 | 354 | 355 |
| **Bearish** | `0` | 1,760 | 15.12% | 1,232 | 264 | 264 |

---

## 5. Before vs. After Preprocessing Verification Examples

The following real samples demonstrate the transformation from noisy raw inputs to clean inputs:

#### Example 1 (`Bearish`)
* **Raw**: `$BYND - JPMorgan reels in expectations on Beyond Meat https://t.co/bd0xbFGjkT`
* **Cleaned**: `BYND - JPMorgan reels in expectations on Beyond Meat`

#### Example 2 (`Bearish`)
* **Raw**: `$CCL $RCL - Nomura points to bookings weakness at Carnival and Royal Caribbean https://t.co/yGjpT2ReD3`
* **Cleaned**: `CCL RCL - Nomura points to bookings weakness at Carnival and Royal Caribbean`

#### Example 3 (`Bearish`)
* **Raw**: `$FTI - TechnipFMC downgraded at Berenberg but called Top Pick at Deutsche Bank https://t.co/XKcPDilIuU`
* **Cleaned**: `FTI - TechnipFMC downgraded at Berenberg but called Top Pick at Deutsche Bank`

#### Example 4 (`Bearish`)
* **Raw**: `$I - Intelsat cut to Market Perform at Raymond James https://t.co/YsvsMSQRIb`
* **Cleaned**: `I - Intelsat cut to Market Perform at Raymond James`

#### Example 5 (`Bearish`)
* **Raw**: `$VCLT $SPLB $IGLB - Guggenheim's Minerd sees more gloom ahead in stocks https://t.co/NKYQgy2o3J`
* **Cleaned**: `VCLT SPLB IGLB - Guggenheim's Minerd sees more gloom ahead in stocks`

---

## 6. Model Training & Pipeline Integration in FinAgent 2.0

```mermaid
flowchart LR
    A["Clean Dataset (train.csv)"] --> B["FinBERT Fine-Tuning (PyTorch/HuggingFace)"]
    B --> C["Trained Model Checkpoint (models/sentiment/)"]
    C --> D["Market Sentiment Agent (src/nlp/finbert_sentiment.py)"]
    D --> E["Time-Decay Weighted Scoring"]
    E --> F["LangGraph Bull/Bear Adversarial Debate"]
```

* **Recommended Tokenizer Setting**: `max_length=64` (covers >95% of distribution without wasteful padding).
* **Loss Function**: Weighted Cross-Entropy or Focal Loss to account for class imbalance.
* **Evaluation Metrics**: Macro F1-Score, Precision, Recall, Confusion Matrix, and ROC-AUC.
