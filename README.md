# 🛒 GBB Data Warehouse Management System (MKT322 – CA2)

Live CRUD management system on the **CA1 business data** stored in MySQL.
Frontend: **Streamlit** • Backend: **MySQL** database/table `gbb_data_warehouse`.

## Table used
`gbb_data_warehouse(Date, VchType, Party, Product, Qty, Rate, Amount, Month)`
- `VchType` ∈ Sales, Sales Return, Purchase, Purchase Return, Payment, Receipt
- Date / Rate / Month are stored as text, so the app auto-detects the Date and Month text style and writes new rows in the same style (override with `date_format` / `month_format` in secrets if needed).
- If the table has no primary key, the app adds an auto-increment `row_id` primary key on first run (required for UPDATE / DELETE). Existing data is untouched.

## Features
- **Create / Read / Update / Delete** through Streamlit forms
- Filters: date range, voucher type, party, product, text search; CSV download; KPIs and charts
- Validation: party required, product + qty required for sales/purchase types, amount > 0, auto Amount = Qty × Rate
- Month is derived automatically from the Date
- Writes go straight to MySQL and the cache is cleared, so changes appear instantly

## Run locally
```bash
pip install -r requirements.txt
cp .streamlit/secrets.toml.example .streamlit/secrets.toml    # set host/user/password
streamlit run app.py
```

## Deploy (Streamlit Community Cloud)
1. Export the table from MySQL Workbench (Server → Data Export) and import it into a free cloud MySQL (Aiven / TiDB Cloud / Railway).
2. Push this repo to GitHub (`secrets.toml` is git-ignored).
3. share.streamlit.io → New app → repo, branch `main`, file `app.py`.
4. Advanced settings → Secrets → paste the `[mysql]` block with the cloud credentials.

**Live app:** `<paste URL>`
