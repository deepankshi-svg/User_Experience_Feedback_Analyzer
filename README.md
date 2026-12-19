# User Experience Feedback Analyzer

A full-stack web application built with **Python (Flask)**, **Scikit-learn**, **Pandas**, **Chart.js**, and **SQLite** (with an optional switch to **MySQL**) that analyzes user feedback emotions and connects them to application features.

All existing datasets, training scripts, and trained model files (`.pkl`) are preserved and reused directly.

---

## Features

1. **Home Page (`/`)**
   - Clean overview of the project, live feedback counts, dataset emotion counts, supported UX features, and verified test evaluation metrics from `final_emotion_model.pkl`.
2. **Individual Feedback Analysis (`/analyze`)**
   - Enter any user comment (or click a sample feedback button).
   - Predicts probabilities for all **9 emotions** supported by your model (`Joy`, `Trust`, `Fear`, `Surprise`, `Sadness`, `Disgust`, `Anger`, `Anticipation`, `Neutral`).
   - Displays both a Chart.js probability bar chart and threshold comparison bars using `emotion_thresholds.pkl`.
   - Identifies application features and maps emotions to them (including multi-feature feedback).
3. **CSV Upload & Batch Analysis (`/upload`)**
   - Safe drag-and-drop CSV upload (`.csv` only, max 5 MB, up to 5,000 rows).
   - Automatically detects feedback columns (`feedback`, `comment`, `review`, `sentence`, etc.) and lets you pick a column manually.
   - Displays summary KPIs, a Chart.js emotion distribution chart, and a searchable results table.
   - Allows downloading the analyzed results as a CSV file (with formula-injection protection).
4. **Analytics Dashboard (`/dashboard`)**
   - Total feedback analyzed (single vs CSV).
   - Emotion distribution bar chart, emotion share doughnut chart, and percentage breakdown tiles.
   - Feature-wise emotion analysis stacked bar chart.
   - Frequently reported UX issues and actionable improvement suggestions.
5. **Feedback History (`/history`)**
   - Automatically stores every analyzed single comment and CSV batch in SQLite.
   - Search and filter by keyword, emotion, feature, or source (`single` / `csv`).
   - View full detail modal, delete individual records, or export all history to CSV.

---

## Project Structure

```text
User_Experience_Feedback_Analyzer/
├── app.py                        # Main Flask server (page routes + REST APIs)
├── config.py                     # Configuration (paths, upload limits, SQLite/MySQL switch)
├── requirements.txt              # Python package dependencies
├── sample_feedback.csv           # Sample 15-row CSV to test batch upload immediately
├── README.md                     # Setup and usage guide
├── analyzer/
│   ├── __init__.py
│   ├── model_service.py          # Loads final_emotion_model.pkl, vectorizer, thresholds
│   ├── feature_extractor.py      # Multi-feature UX detection & clause-level emotion mapping
│   ├── insights.py               # Dashboard aggregation, issues & improvement suggestions
│   └── database.py               # SQLite repository (with optional MySQL backend support)
├── templates/
│   ├── base.html                 # Shared responsive sidebar layout
│   ├── home.html
│   ├── analyze.html
│   ├── upload.html
│   ├── dashboard.html
│   └── history.html
├── static/
│   ├── css/style.css             # Clean white & light-blue dashboard styling
│   └── js/
│       ├── main.js               # Shared helpers & mobile sidebar toggle
│       ├── analyze.js
│       ├── upload.js
│       ├── dashboard.js
│       └── history.js
├── database/                     # Auto-created SQLite DB (feedback_analyzer.db)
├── uploads/                      # Temporary upload folder (auto-cleaned after analysis)
├── exports/                      # Generated downloadable CSV reports
├── data/                         # UNTOUCHED existing datasets
├── venv/                         # Existing virtual environment
├── final_emotion_model.pkl       # Existing trained model (integrated)
├── final_tfidf_vectorizer.pkl    # Existing TF-IDF vectorizer (integrated)
├── emotion_thresholds.pkl        # Existing validation-tuned thresholds (integrated)
└── (all original Python scripts and experimental .pkl files preserved untouched)
```

---

## Existing Model Details (Verified, Not Invented)

- **Algorithm:** `OneVsRestClassifier(LogisticRegression(max_iter=2000, class_weight="balanced"))`
- **Vectorizer:** `TfidfVectorizer(max_features=3000, ngram_range=(1, 2), min_df=2)` (1,927 vocabulary features)
- **Dataset:** `data/final_dataset.csv` (1,086 unique non-rejected sentences)
- **Split (`final_evaluation.py`):** 760 train / 163 validation / 163 test (`random_state=42`)
- **Verified Test Scores:** Micro F1 = `0.510`, Macro F1 = `0.356`, Weighted F1 = `0.530`

| Emotion      | Dataset Count | Tuned Threshold | Precision | Recall | F1   | Test Support |
|--------------|---------------|-----------------|-----------|--------|------|--------------|
| Joy          | 370           | 0.50            | 0.76      | 0.62   | 0.68 | 60           |
| Trust        | 151           | 0.40            | 0.34      | 0.86   | 0.49 | 21           |
| Fear         | 24            | 0.50            | 0.00      | 0.00   | 0.00 | 3            |
| Surprise     | 54            | 0.50            | 0.40      | 0.14   | 0.21 | 14           |
| Sadness      | 303           | 0.45            | 0.57      | 0.78   | 0.66 | 45           |
| Disgust      | 50            | 0.50            | 0.25      | 0.25   | 0.25 | 8            |
| Anger        | 27            | 0.20            | 0.07      | 0.75   | 0.12 | 4            |
| Anticipation | 180           | 0.45            | 0.47      | 0.70   | 0.56 | 23           |
| Neutral      | 87            | 0.65            | 0.50      | 0.15   | 0.24 | 13           |

---

## How to Run Locally (Beginner Step-by-Step for Windows)

Open **PowerShell** (or VS Code Terminal) inside the project folder:

### Step 1: Go to the project folder
```powershell
cd "C:\Users\Deepankshi\OneDrive\Desktop\User_Experience_Feedback_Analyzer"
```

### Step 2: Activate your existing virtual environment
```powershell
.\venv\Scripts\Activate.ps1
```
*(If PowerShell shows an execution policy error, run `Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass` first, then run `.\venv\Scripts\Activate.ps1` again. Or you can use Command Prompt and run `venv\Scripts\activate.bat`.)*

### Step 3: Verify / install dependencies (already installed in your `venv`)
```powershell
pip install -r requirements.txt
```

### Step 4: Start the Flask web application
```powershell
python app.py
```

### Step 5: Open the website in your browser
Visit:
```text
http://127.0.0.1:5000
```

To stop the server later, press `Ctrl + C` in the terminal.

---

## Testing CSV Upload Quickly

A ready-to-use test file **`sample_feedback.csv`** (15 realistic UX reviews covering Login, Payment, Design, Navigation, Performance, Sync, Notifications, Privacy, and Support) is included in the project root.

1. Open **CSV Upload** in the sidebar.
2. Select or drag `sample_feedback.csv`.
3. Click **Analyze CSV**.
4. View the chart and table, then click **Download Analyzed CSV**.
5. Visit **Dashboard** and **History** to see the stored analytics update live.

---

## Migrating from SQLite to MySQL Later

The database layer (`analyzer/database.py`) already supports switching to MySQL with minimal setup:

1. Install PyMySQL:
   ```powershell
   pip install pymysql
   ```
2. Create an empty MySQL database:
   ```sql
   CREATE DATABASE ux_feedback_analyzer CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
   ```
3. Set environment variables before running `python app.py`:
   ```powershell
   $env:DB_BACKEND = "mysql"
   $env:MYSQL_HOST = "localhost"
   $env:MYSQL_PORT = "3306"
   $env:MYSQL_USER = "root"
   $env:MYSQL_PASSWORD = "your_mysql_password"
   $env:MYSQL_DATABASE = "ux_feedback_analyzer"
   python app.py
   ```
   The `feedback_history` table will be created automatically on startup.
