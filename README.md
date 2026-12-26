# 🌙 Zippto Night Owl

**An end-to-end analytics and experimentation workflow combining DuckDB SQL cleaning, statistical experimentation and a Streamlit CFO dashboard.**

- **Live dashboard:** https://zippto-economics.streamlit.app/
- **Report and CFO memo:** [report.pdf](report.pdf)

## 📌 Project Overview
Zippto Night Owl evaluates Zippto's 00:00–04:00 IST night delivery and an 8-week randomised free-delivery experiment. The project covers raw data reconciliation, unit economics, experiment analysis and an interactive dark-themed executive app.

## 🎯 Modules and Pipeline

### 1. 🧹 SQL Cleaning and Reconciliation
- **Ingestion and normalisation:** converts 102,224 UTC rows to IST (+5 h 30 min) and standardises 102,359 non-standard city spellings across Bengaluru, Mumbai, Gurugram and Hyderabad.
- **Deduplication and filtering:** removes 3,702 duplicate rows by `order_id` and 900 test orders, and excludes 8,661 cancelled orders.
- **Refund netting:** nets 10,005 `-R` refund rows to their original orders, giving 316,981 clean delivered orders (16.89% night share since 28 September 2026).

### 2. 📈 Unit Economics and Experimentation
- **Cost-sheet modelling:** 22% of (GMV − discount) plus delivery fee, minus hourly rider cost (₹58.00 per night order), ₹7.00 packaging and ₹2,300 per night store per night.
- **Experiment readout:** 42,000 assigned users (21,098 free delivery, 20,902 control; sample ratio p = 0.34) with Welch t-tests, delta-method AOV, regression adjustment and weekly novelty checks. The lift fell from 36.6% in week 1 to about 0% in week 8.
- **CFO verdict:** stop free night delivery. Keep Bengaluru and Mumbai nights under a 4-week review (about 37 orders per store-night), and close Gurugram and Hyderabad nights.

| City | Night margin/order, actual | Estimated if everyone pays the fee |
|---|---|---|
| Bengaluru | −₹1.77 | +₹7.54 |
| Mumbai | −₹9.41 | −₹1.25 |
| Gurugram | −₹50.65 | −₹46.54 |
| Hyderabad | −₹52.14 | −₹43.49 |

The estimates scale up the control group's behaviour, so treat them as indicative.

### 3. 📊 Streamlit CFO Dashboard
- **Interface:** dark theme from `.streamlit/config.toml`, powered by `dashboard_data.parquet`.
- **Filters:** headline cards, order share, city comparison, trend and drill-down follow the filters. The margin bridge, break-even chart and experiment tab show fixed results from the scripts.
- **Refund sensitivity:** deducting full refunds moves night margin from −₹21.52 to −₹34.44 per order.

## 🔄 Data Flow
```text
Raw CSV/JSON (orders, stores, experiment assignment, rider costs)
     │
cleaning.sql + questions.sql ──▶ orders_clean, order_margin
     ├──▶ economics.py   ──▶ margin by hour band and city
     ├──▶ experiment.py  ──▶ balance, effects, weekly lift
     └──▶ build_data.py  ──▶ dashboard_data.parquet ──▶ app.py
```

## 🧩 Module Breakdown
| Module | Files | Focus | Output |
|---|---|---|---|
| Cleaning | `cleaning.sql`, `questions.sql`, `run_queries.py` | IST and city fixes, deduplication, refunds, 12 questions | Clean tables and 12 answers |
| Analysis | `economics.py`, `experiment.py` | Margin, balance, effects, novelty | Printed readouts |
| Dashboard | `build_data.py`, `app.py`, `config.toml` | Data export and Streamlit UI | Interactive dashboard |

## 💡 Key Takeaways
- **Unit economics gap:** a night order leaves ₹48.70 after rider and packaging cost, against ₹70.22 of store cost. Stores average 32.7 orders a night and need 47.2. Day margin is ₹97.17 per order.
- **Free delivery:** night orders per user rose 14.85%, but there was no clear gain in the number of night customers.
- **Quality check:** review against the data caught an earlier dashboard bug that mislabelled −12.47 as "adjusted night margin" and bypassed filters.

## 🛠️ Tech Stack
- **Query and storage:** DuckDB SQL, Parquet (`pyarrow`), CSV/JSON
- **Analytics:** Python, `pandas`, `numpy`, `scipy`
- **Dashboard:** Streamlit, Plotly
- **Reporting:** `report.pdf` (CFO memo and 12-question SQL reference)

## 📂 Repository Structure
```text
zippto-night-owl/
├── .streamlit/config.toml    # Dashboard theme
├── data/                     # Dataset files (local only, not committed)
├── .gitignore
├── app.py                    # Streamlit dashboard
├── build_data.py             # Builds the dashboard data file
├── cleaning.sql              # Cleaning and refund netting
├── dashboard_data.parquet    # Order-level dashboard data
├── economics.py              # Unit economics
├── experiment.py             # Free delivery vs control
├── LICENSE
├── questions.sql             # The 12 business questions
├── README.md
├── report.pdf                # CFO memo and analysis report
├── requirements.txt
└── run_queries.py            # Runs both SQL files
```

## 🚀 Quick Start
Download the dataset and put its CSV files in `data/`.

```bash
git clone https://github.com/RjRitesh07/zippto-night-owl.git
cd zippto-night-owl
python -m venv venv
venv\Scripts\activate        # macOS/Linux: source venv/bin/activate
pip install -r requirements.txt duckdb numpy scipy
python run_queries.py
python economics.py
python experiment.py
python build_data.py
streamlit run app.py
```

## 🔮 Future Enhancements
- **Interference testing:** check for store and rider spillover between experiment groups, and track daytime retention.
- **Fixed-cost sensitivity:** check how much of the ₹2,300 night store cost can be saved before closing Gurugram and Hyderabad.
