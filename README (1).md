# PhonePe Pulse: Digital Payments Analysis

Analysis of PhonePe Pulse data (2018 to 2022): transactions, registered users, device brands and
state and district trends. The project has a cleaning script and an interactive Streamlit app.
Power BI and Tableau dashboards use the same cleaned files.

## Project structure

```
phonepe_project/
├── data/            # raw CSV files (you add these)
├── cleaned_data/    # created by cleaning.py
├── cleaning.py      # cleans the six CSV files
├── app.py           # Streamlit dashboard
├── requirements.txt
└── README.md
```

## Data files (put all six in `data/`)

| File | Content |
|---|---|
| aggregated_transaction.csv | Transactions by state, quarter and type |
| aggregated_user.csv | Users by state, quarter and device brand |
| map_transaction.csv | Transactions by district |
| map_user.csv | Registered users by district |
| top_transaction.csv | Top districts by transactions |
| top_user.csv | Top districts by registered users |

## Setup and run

```bash
python -m venv venv
venv\Scripts\activate          # Windows
# source venv/bin/activate     # macOS / Linux
pip install -r requirements.txt

python cleaning.py             # reads data/, writes cleaned_data/
streamlit run app.py
```

## What cleaning.py does

- Drops the `Unnamed: 0` index column and duplicate rows
- Removes rows with missing keys or negative numbers
- Converts `year` and `quarter` to integers and keeps quarters 1 to 4
- Standardises names: `andaman-&-nicobar-islands` becomes `Andaman & Nicobar Islands`;
  `south andaman district` becomes `South Andaman`
- Adds a `period` column such as `2022 Q4`

## App features

- Sidebar filters for year, quarter and state
- KPIs: total transactions, total value, average transaction, registered users
- Tabs: Overview, Transactions, Users, Geography (India map, needs internet) and Insights
- Insights tab estimates the share of India's population using PhonePe (population is editable)

## Notes

- Registered users are cumulative, so the app uses the latest selected period instead of summing quarters.
- Amounts are in rupees; 1 lakh crore = ₹1 trillion.
- Registered accounts are not the same as active people.
