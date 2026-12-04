# Electricity Consumption Analytics for a Steel Plant

**Name:** Kendry Lim  
**NIM:** 2802428173  
**Class:** LA18  
**Course:** Enterprise Analytics (ISYS6933003) — UAS Take-Home Project

## Case summary
DAEWOO Steel Co. Ltd, a small-scale steel plant in Gwangyang, South Korea, pays for electricity on KEPCO's industrial time-of-use tariff, so the timing of consumption drives the bill as much as its volume. Acting as a business analyst for the plant's energy manager and production planning manager, this project takes one year of 15-minute meter data (35,040 readings, 2018) through a full analytics workflow. It shows where the electricity cost comes from, forecasts next-day consumption with a Gradient Boosted Trees model (R² = 0.70), and uses a daily linear programme to recommend moving flexible load out of the most expensive tariff band, saving an estimated 2.7–8.1% of the annual energy cost.

## Dataset
- **Name:** Steel Industry Energy Consumption
- **Source:** UCI Machine Learning Repository, dataset 851 — https://archive.ics.uci.edu/dataset/851/steel+industry+energy+consumption (DOI: https://doi.org/10.24432/C52G8C)
- **License:** Creative Commons Attribution 4.0 International (CC BY 4.0)
- **File in this repository:** `data/raw/Steel_industry_data.csv` (35,040 rows × 11 columns, 2.6 MB)
- **Tariff prices (assumption):** KEPCO Industrial Service (B), High-voltage A, Option II time-of-use energy prices

## Key questions
| Type | Key question |
|---|---|
| Descriptive | When, and in which tariff band, is the plant's electricity consumption and cost concentrated? |
| Predictive | Can we forecast the plant's consumption for every 15-minute interval of the next day, using only information available before that day? |
| Prescriptive | How should the plant redistribute its flexible load across tariff bands to minimise electricity cost, and how much could it save per year? |

## Dashboard
- **Public link:** https://YOUR-APP.streamlit.app ← *replace after deploying*
- **Source:** `dashboard/app.py` (Streamlit + Plotly), reading the files in `data/processed/`
- **Screenshots:** `dashboard/screenshots/`

## Repository structure
```
├── README.md
├── requirements.txt
├── report/          final report (DOCX)
├── notebook/        2802428173_analysis.ipynb
├── dashboard/       app.py, launchers, screenshots/
├── data/raw/        original CSV from UCI
├── data/processed/  cleaned data and dashboard tables (written by the notebook)
└── pipeline/        data_pipeline.png
```

## How to run the notebook
**On a laptop (recommended)**
1. Install Python 3.10 or newer.
2. In a terminal at the repository root: `pip install -r requirements.txt notebook`
3. Start Jupyter: `jupyter notebook`, open `notebook/2802428173_analysis.ipynb`, then *Kernel → Restart & Run All*.

**In Google Colab**
1. Create a new notebook and run:
   ```
   !git clone https://github.com/kendry67-69/uas-2802428173-steel-energy.git
   %cd uas-2802428173-steel-energy/notebook
   ```
2. Open `notebook/2802428173_analysis.ipynb` from the cloned folder and choose *Runtime → Run all*.

All paths are relative (`../data/raw/...`), and the random seed is fixed (`RANDOM_STATE = 42`), so the results are reproducible.

## How to run the dashboard locally
From the repository root: `pip install -r requirements.txt` then `streamlit run dashboard/app.py`.  
On Windows you can also double-click `dashboard/Jalankan_Dashboard_Windows.bat`.

## Use of AI tools
I used **Claude (Anthropic)** in this project to suggest candidate datasets, to write and debug the Python code for the notebook and the Streamlit dashboard, to suggest suitable methods (Gradient Boosted Trees, linear programming), and to draft and edit the English of the report. All data is real and comes from the UCI repository; every number in the report is produced by the notebook. I ran and checked the code myself and can explain every cell. Details, example prompts and the changes I made are in the appendix of the report.
