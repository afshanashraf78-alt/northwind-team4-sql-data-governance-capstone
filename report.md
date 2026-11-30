# Northwind Sales Analysis & Data Governance Audit

**Team 4 Capstone Project**  
**Team:** Khadija (SQL and business analysis) · Afshan Ashraf (data quality and governance audit) · Fizza (visualization and written findings)  
**Dataset:** Northwind SQLite sample database, source repository `jpwhite3/northwind-SQLite3`  
**Date:** 30 November 2026

## Executive conclusion

This project joins commercial analysis with an audit of whether the numbers can be trusted. The included Northwind database contains 13 tables, 16,282 orders, and 609,283 order lines dated 10 July 2012 to 28 October 2023. Under the stated calculation, net sales total **448.39 million sample-data units**. The source is an instructional/tutorial database; neither the currency nor the provenance of the expanded rows is established. Treat all trends as method demonstrations, not as actual-company claims.

The strongest concrete example of quality changing a business interpretation is the customer ranking. Grouped by customer ID, B's Beverages leads at 6.15 million; grouped by company name, **IT** leads at 9.75 million because two customer IDs share that company name. Until those records are reconciled, the phrase “best customer” is ambiguous. For delivery, 3,755 of 16,261 shipped orders (23.09%) were shipped after the required date. A further 21 orders have no shipped date and are not included in that late-rate denominator.

## 1. Scope, source, and method

The business questions are: which customers, products, categories, and destinations contribute the most net sales; what does employee order revenue look like; and how frequently were orders shipped after the required date? The audit tests missing values, duplicates, key relationships, date plausibility, numeric ranges, and fields that identify customers or employees.

The project uses the public Northwind SQLite sample database identified in the capstone brief. It is a version of the Microsoft Access Northwind tutorial schema, re-engineered for SQLite. The source license notice is retained in `data/NORTHWIND_SOURCE_LICENSE.txt`; source and schema attribution are in the README. All analysis is read-only.

**Net sales definition:** `UnitPrice × Quantity × (1 − Discount)` at order-line level, summed after joining to dimensions. Discounts are treated as fractions. No tax, freight, currency conversion, returns, or cost-of-goods data is included. Delivery lateness means `ShippedDate > RequiredDate`; orders with null `ShippedDate` are kept separate as unresolved/open-or-missing status. Date-only comparisons use SQLite `julianday`.

## 2. Database map and exploratory analysis

The 13 source tables are `Categories`, `CustomerCustomerDemo`, `CustomerDemographics`, `Customers`, `EmployeeTerritories`, `Employees`, `Order Details`, `Orders`, `Products`, `Regions`, `Shippers`, `Suppliers`, and `Territories`. The main analysis path is `Customers → Orders → Order Details → Products → Categories`. Orders also link to `Employees` (sales representative) and `Shippers` (carrier). Products link to `Suppliers`; `Employees.ReportsTo` is a self-reference; `EmployeeTerritories` connects employees to `Territories`, which connect to `Regions`; `CustomerCustomerDemo` bridges customers and customer-demographic labels.

| Table | Rows | Main role |
|---|---:|---|
| Orders | 16,282 | Order dates, customer/employee/carrier, delivery fields |
| Order Details | 609,283 | Product, quantity, unit price, discount per line |
| Customers | 93 | Customer/account and contact/location attributes |
| Employees | 9 | Employee, hierarchy, and personal information |
| Products | 77 | Product, price, stock and category/supplier links |
| Suppliers | 29 | Supplier and contact information |
| Categories | 8 | Product category dimension |
| Shippers | 3 | Carrier dimension |
| Territories | 53 | Sales territories |
| EmployeeTerritories | 49 | Employee-territory bridge |
| Regions | 4 | Territory region dimension |
| CustomerCustomerDemo | 0 | Customer-demographic bridge (empty in this copy) |
| CustomerDemographics | 0 | Demographic labels (empty in this copy) |

The empty customer-demographic tables are not missing order data, but they mean that demographic-segment analysis is unavailable. More full table counts are in `outputs/table_inventory.csv`.

## 3. Business findings

### Customers

Customer ranking depends on the grouping key. At the individual **CustomerID** level, B's Beverages is the largest account at **6.15 million** across 210 orders. At **CompanyName** level, IT is largest at **9.75 million** across two customer IDs. This apparent high-value account may represent a legitimate multi-record company, test data, or a data-entry issue; the database alone cannot tell us. The two IDs should be reviewed with a business owner and not merged automatically. See `outputs/top_customers.csv` and `outputs/top_customer_companies.csv`.

### Products and categories

Beverages is the leading category at **92.16 million** (about 20.6% of total calculated sales). The top product by net sales is **Côte de Blaye** at **53.27 million**. Product concentration may be useful for inventory and supplier planning, but the data does not include margin, stockout history, or procurement cost, so sales are not equivalent to profit or replenishment priority.

![Net sales by product category](outputs/charts/sales_by_category.png)

### Destination markets

The USA is the leading shipping destination at **63.86 million** across 2,328 orders; Germany is second at 59.09 million, followed by France at 49.12 million. This ranking uses `ShipCountry`, which describes the shipping destination, not necessarily customer domicile or market ownership.

![Top destination countries by net sales](outputs/charts/sales_by_country.png)

### Employee performance

Descriptive net sales handled by employee range from approximately **48.31 million** (Andrew Fuller) to **51.49 million** (Margaret Peacock). The range is relatively narrow, but this should not be interpreted as an employee-efficiency ranking: the sample does not adjust for tenure, territory, order assignment, product mix, workload, or employment period. Staff names and sales-linked performance should remain internal and access-controlled.

![Net sales handled by employee](outputs/charts/employee_performance.png)

### Delivery timeliness

Of 16,261 orders with a recorded shipped date, **3,755 (23.09%)** shipped after the required date; mean order-to-ship time is 7.8 days. There are **21** null shipment dates (0.13% of all orders). These may be open orders or missing events; they cannot safely be called late without a status definition. Late shares by shipper range from about 22.9% to 23.3%, a small observed spread that does not establish carrier causation.

![Shipped order lateness](outputs/charts/delivery_performance.png)

## 4. Data quality audit

### Checks with no detected violations

- No duplicate `OrderID`, `CustomerID`, or `ProductID` primary-key values were found in the tested tables.
- No duplicate `(OrderID, ProductID)` order-line keys were found.
- No orphan order references to customers, employees, or shippers were detected.
- No shipped-before-order or required-before-order date anomalies were found.
- No negative order-line prices, nonpositive quantities, or discounts outside 0–1 were found.

These results support internal consistency for these specific rules; they do not prove completeness or correctness of every field.

### Missing values and interpretation

| Table / field | Missing rows | Interpretation / impact |
|---|---:|---|
| Customers.Address, City, Region, Country, Phone | 2 each | Some customer profiles are incomplete; impact depends on whether each field is required for the business process. |
| Customers.PostalCode | 3 | May hinder delivery/contact; validate by destination requirements. |
| Customers.Fax | 24 of 93 | Likely optional/legacy field; do not treat as equivalent to missing phone. |
| Employees.ReportsTo | 1 of 9 | Could be the top-level manager; likely structurally valid, not automatically a defect. |
| Orders.ShippedDate | 21 of 16,282 | Open shipment vs missing event cannot be distinguished. Delivery KPI is conditional on recorded shipments. |
| Orders.ShipPostalCode | 172 | May affect carrier processing or geographic reporting; assess against shipping workflow. |
| Suppliers.Region | 1 of 29 | May be optional internationally; confirm standard. |
| Suppliers.Fax | 16 of 29 | Likely optional contact field. |
| Suppliers.HomePage | 24 of 29 | Likely optional; not an order-join key. |

The **CompanyName “IT” appears on two CustomerIDs**. It is not a primary-key duplicate and may be valid, but it materially changes company-level customer ranking. Investigate ownership and duplicate-account rules before consolidation or reporting.

The Orders table contains 172 missing postal codes and 21 missing shipment dates, but otherwise the key date fields used in the analysis have no nulls. See `outputs/missing_value_profile.csv` for the broader null scan.

## 5. Data governance and privacy assessment

| Table / field group | Classification | Risk and recommended handling |
|---|---|---|
| Customers: CustomerID, CompanyName, ContactName, ContactTitle | Account/contact identifiers | Restrict to sales/service roles; pseudonymize IDs for broad analysis; avoid contact names in public outputs. |
| Customers: address, city, region, postal code, country, phone, fax | Direct contact and location data | Limit collection/access to operational needs; mask in exports; encrypt in transit and at rest; retention/deletion policy. |
| Employees: IDs, names, birth date, home phone, extension, address, photo, photo path, reporting line | Workforce personal data; DOB/photo/home contact are sensitive in context | HR-only access for DOB/photo/home phone; exclude them from analyst extracts; use aggregated performance reporting with appropriate access. |
| Orders: customer/employee IDs, ship name/address/city/postal code/country, order/required/shipped dates | Transaction and delivery-location data, linkable to individuals/accounts | Separate operational access from general analytics; minimize fields in extracts; avoid row-level public release. |
| Suppliers: contact names, addresses, phone/fax, homepage | Business contact details, potentially identifying a person | Restrict and minimize direct contacts; public business information still should not be overexposed. |

Recommended controls are least-privilege role-based access; encryption at rest and in transit; masked or pseudonymized extracts; a purpose and retention schedule; controlled handling of employee birth dates/photos; and a documented incident/contact procedure. Public charts in this report use aggregates and do not contain phone numbers, street addresses, birth dates, or photos.

## 6. Action plan

1. **Clarify shipment state:** resolve the 21 null `ShippedDate` records with an explicit status such as open, cancelled, or shipment event missing; then publish the late KPI with a defined denominator.
2. **Resolve customer identity ambiguity:** review the two customer IDs associated with CompanyName “IT”; define whether reporting should be by record, legal entity, or parent company.
3. **Set field-level completeness rules:** establish requiredness for address/location/phone by workflow; keep fax and homepage optional unless a business need says otherwise.
4. **Protect personal data:** remove direct contact and employee-sensitive fields from public or broad-access datasets; apply minimization, masking, access, and retention controls.
5. **Re-run checks at source:** operationalize duplicate, missingness, foreign-key, date-order and numeric-range checks on production data, with owners and thresholds.
6. **Validate decision metrics:** confirm the source extract, currency, scale, returns/discount conventions, period and order-status rules before using results for budgets or performance decisions.

## 7. Reproducibility and deliverables

- `sql/business_analysis.sql`: commented SQL for counts, category/customer/product/geography/employee sales and delivery performance.
- `sql/data_quality_audit.sql`: read-only audit checks for missingness, duplicates, orphans, dates, numeric ranges, and privacy field inventory.
- `notebooks/northwind_capstone.ipynb`: executed EDA, query outputs, visualization, and interpretation.
- `src/build_outputs.py`: regenerates result CSVs, charts, and one-page manager PDF.
- `outputs/executive_summary.pdf`: standalone manager brief.
- `src/run_sql.py`: runs either SQL script using Python's built-in SQLite interface and prints result sets.
- `outputs/*.csv` and `outputs/charts/*.png`: supporting results and chart files.

Run from the repository root:

```bash
python -m pip install -r requirements.txt
python src/build_outputs.py
jupyter notebook notebooks/northwind_capstone.ipynb
```

The SQL files can be run with `python src/run_sql.py business_analysis` and `python src/run_sql.py data_quality_audit`; the SQLite shell commands also work if the `sqlite3` CLI is installed.
