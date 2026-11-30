# Northwind Sales Analysis & Data Governance Audit

**DataCamp Fellowship — Team 4 Capstone**  
**Team:** Khadija · Afshan Ashraf · Fizza

This project answers commercial questions with SQL and audits whether the source data is complete, consistent, and handled responsibly. It implements the Northwind brief: sales by customer/product/category/destination/employee, delivery timeliness, data-quality checks, personal-data inventory, visual findings, and a manager-ready summary.

> **Important limitation:** the database is a tutorial/sample dataset, not verified current company data. This copy contains 16,282 orders dated 2012–2023 and 609,283 order lines. The currency and the provenance of expanded records are not specified in the source materials. Treat all totals as sample-data units and do not use them for real commercial decisions.

## Deliverables

- `sql/business_analysis.sql` — commented, runnable SQL for EDA and business questions, including the comparison of customer-ID vs company-name ranking.
- `sql/data_quality_audit.sql` — read-only tests for missing values, duplicates, key orphans, dates, numeric ranges, and privacy field inventory.
- `notebooks/northwind_capstone.ipynb` — executed Jupyter notebook with queries, tables, charts, interpretation, audit checks, and limitations.
- `report.md` — full connected findings and data-quality/governance assessment.
- `outputs/capstone_report.pdf` — PDF report.
- `outputs/executive_summary.pdf` — one-page manager summary.
- `src/build_outputs.py` — regenerates query output CSVs, plots, and the executive summary.
- `src/create_notebook.py` — rebuilds and executes the notebook.
- `src/run_sql.py` — executes either SQL file with Python's built-in SQLite driver and prints result sets.
- `outputs/*.csv`, `outputs/charts/*.png` — evidence and supporting visuals.
- `data/northwind.db` — source sample database; source MIT license is preserved in `data/NORTHWIND_SOURCE_LICENSE.txt`.

## Reproduce

Requirements: Python 3.10+ and SQLite. From the repository root:

```bash
python -m pip install -r requirements.txt
python src/build_outputs.py
python src/create_notebook.py
```

Open `notebooks/northwind_capstone.ipynb` in Jupyter from the repository root. Run the SQL scripts without a separate SQLite shell:

```bash
python src/run_sql.py business_analysis
python src/run_sql.py data_quality_audit
```

If the `sqlite3` command-line program is installed, the same scripts can also be run with `sqlite3 data/northwind.db < sql/business_analysis.sql` and `sqlite3 data/northwind.db < sql/data_quality_audit.sql`.

The business formula is `UnitPrice × Quantity × (1 − Discount)`. Delivery lateness is defined as `ShippedDate > RequiredDate`, and the late-rate denominator includes only orders with a non-null shipped date. The 21 null shipped dates are reported separately.

## Headline findings

- Total calculated net sales: **448.39 million sample-data units**.
- Beverages is the leading category: **92.16 million**.
- The top destination is the USA: **63.86 million**.
- Côte de Blaye is the top product by calculated sales: **53.27 million**.
- **3,755 / 16,261 shipped orders (23.09%)** were later than their required date.
- A duplicate company name, **IT**, appears on two customer IDs. Grouping by company name makes it the largest customer group at **9.75 million**, while the largest individual customer-ID record is B's Beverages at **6.15 million**. The ambiguity is explicitly flagged; do not automatically merge these records.
- Tested duplicate primary keys, order foreign-key orphans, impossible date chronology, and invalid price/quantity/discount ranges were all zero. Missing values still exist in multiple optional and operational fields.

## Privacy and attribution

The database includes sample customer/employee contact and location fields, employee date of birth, and photo-related fields. The provided reports use aggregated results and avoid exporting street addresses, phone numbers, birth dates, or photos. Do not add row-level personal/contact information to a public repository. The database is from [`jpwhite3/northwind-SQLite3`](https://github.com/jpwhite3/northwind-SQLite3); see its preserved MIT license notice in `data/`.
