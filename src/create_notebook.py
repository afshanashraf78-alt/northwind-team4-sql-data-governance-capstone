from pathlib import Path
import nbformat as nbf
from nbclient import NotebookClient

ROOT=Path(__file__).resolve().parents[1]
nb=nbf.v4.new_notebook()
nb['metadata']={'kernelspec':{'display_name':'Python 3','language':'python','name':'python3'},'language_info':{'name':'python','version':'3'}}
cells=[]
cells.append(nbf.v4.new_markdown_cell("""# Team 4 Capstone — Northwind Sales & Data Governance Audit

**Team:** Khadija (SQL / business analysis), Afshan Ashraf (quality & governance), Fizza (visualization / write-up)  
**Dataset:** Northwind SQLite tutorial database from `jpwhite3/northwind-SQLite3` (MIT license notice in `data/`).  
**Goal:** Answer sales and delivery questions while measuring the reliability and sensitivity of the underlying data.

> **Interpretation limit:** this is a sample/tutorial database. Revenue is calculated from the sample line items and is not evidence of any real company's current performance or currency.
"""))
cells.append(nbf.v4.new_code_cell("""from pathlib import Path
import sqlite3
import pandas as pd
import matplotlib.pyplot as plt
from IPython.display import display

DB = Path('data/northwind.db')
assert DB.exists(), f'Run this notebook from the project root; database not found at {DB.resolve()}'
con = sqlite3.connect(DB)
SALES = 'od.UnitPrice * od.Quantity * (1 - od.Discount)'
pd.set_option('display.max_columns', 30)
"""))
cells.append(nbf.v4.new_markdown_cell("## 1. Exploratory data analysis: shape and coverage"))
cells.append(nbf.v4.new_code_cell("""tables = pd.read_sql_query(\"SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%' ORDER BY name\", con)['name']
row_counts = pd.DataFrame([{'table': t, 'rows': pd.read_sql_query(f'SELECT COUNT(*) AS n FROM \\\"{t}\\\"', con).iloc[0,0]} for t in tables])
display(row_counts)
dates = pd.read_sql_query('SELECT MIN(date(OrderDate)) first_order, MAX(date(OrderDate)) last_order, COUNT(*) orders FROM Orders', con)
display(dates)
"""))
cells.append(nbf.v4.new_markdown_cell("## 2. Commercial findings (SQL-backed)\nNet sales = `UnitPrice × Quantity × (1 − Discount)`. Discounts are fractions (0 to 1)."))
cells.append(nbf.v4.new_code_cell("""category = pd.read_sql_query(f'''SELECT c.CategoryName category, SUM({SALES}) net_sales
FROM \"Order Details\" od JOIN Products p USING(ProductID) JOIN Categories c USING(CategoryID)
GROUP BY c.CategoryName ORDER BY net_sales DESC''', con)
display(category.round(2))
ax=category.sort_values('net_sales').plot.barh(x='category',y='net_sales',legend=False,color='#2878B5',figsize=(8,4),title='Net sales by category')
ax.set_xlabel('Sample-data units'); plt.tight_layout(); plt.show()
"""))
cells.append(nbf.v4.new_code_cell("""top_customer = pd.read_sql_query(f'''SELECT cu.CompanyName, SUM({SALES}) net_sales, COUNT(DISTINCT o.OrderID) orders
FROM Customers cu JOIN Orders o USING(CustomerID) JOIN \"Order Details\" od USING(OrderID)
GROUP BY cu.CustomerID, cu.CompanyName ORDER BY net_sales DESC LIMIT 5''', con)
top_product = pd.read_sql_query(f'''SELECT p.ProductName, SUM({SALES}) net_sales, SUM(od.Quantity) units
FROM \"Order Details\" od JOIN Products p USING(ProductID)
GROUP BY p.ProductID,p.ProductName ORDER BY net_sales DESC LIMIT 5''', con)
by_country = pd.read_sql_query(f'''SELECT o.ShipCountry country,SUM({SALES}) net_sales,COUNT(DISTINCT o.OrderID) orders
FROM Orders o JOIN "Order Details" od USING(OrderID) GROUP BY country ORDER BY net_sales DESC LIMIT 10''',con)
display(top_customer.round(2)); display(top_product.round(2)); display(by_country.round(2))
"""))
cells.append(nbf.v4.new_code_cell("""# Customer identity caveat: grouping by company name merges the two 'IT' customer IDs.
company_rollup = pd.read_sql_query(f'''SELECT cu.CompanyName,COUNT(DISTINCT cu.CustomerID) customer_ids,
SUM({SALES}) net_sales,COUNT(DISTINCT o.OrderID) orders
FROM Customers cu JOIN Orders o USING(CustomerID) JOIN "Order Details" od USING(OrderID)
GROUP BY cu.CompanyName ORDER BY net_sales DESC LIMIT 5''',con)
display(company_rollup.round(2))
"""))
cells.append(nbf.v4.new_code_cell("""employee = pd.read_sql_query(f'''SELECT e.FirstName||' '||e.LastName employee,
COUNT(DISTINCT o.OrderID) orders,SUM({SALES}) net_sales
FROM Employees e JOIN Orders o USING(EmployeeID) JOIN \"Order Details\" od USING(OrderID)
GROUP BY e.EmployeeID ORDER BY net_sales DESC''',con)
display(employee.round(2))
# Descriptive sales are not adjusted for tenure, territory, assignment mix, or workload.
"""))
cells.append(nbf.v4.new_markdown_cell("## 3. Delivery performance"))
cells.append(nbf.v4.new_code_cell("""delivery = pd.read_sql_query('''SELECT COUNT(*) shipped_orders,
SUM(CASE WHEN julianday(ShippedDate)>julianday(RequiredDate) THEN 1 ELSE 0 END) late_orders,
ROUND(100.0*SUM(CASE WHEN julianday(ShippedDate)>julianday(RequiredDate) THEN 1 ELSE 0 END)/COUNT(*),2) late_pct,
ROUND(AVG(julianday(ShippedDate)-julianday(OrderDate)),1) avg_days_to_ship
FROM Orders WHERE ShippedDate IS NOT NULL''',con)
display(delivery)
monthly=pd.read_sql_query(f'''SELECT strftime('%Y-%m',o.OrderDate) month,SUM({SALES}) net_sales
FROM Orders o JOIN \"Order Details\" od USING(OrderID) GROUP BY month ORDER BY month''',con)
ax=monthly.plot(x='month',y='net_sales',legend=False,figsize=(10,3),color='#2878B5',title='Monthly net sales')
ax.tick_params(axis='x',labelrotation=55); plt.ylabel('Sample-data units'); plt.tight_layout(); plt.show()
"""))
cells.append(nbf.v4.new_markdown_cell("""## 4. Data quality checks
Checks include nulls in key descriptive fields, primary-key duplicates, duplicate customer company names, order foreign-key orphans, chronology anomalies, and numeric-range violations. A missing `ShippedDate` may indicate an open order or missing status; it is excluded from the shipped-order late-rate denominator."""))
cells.append(nbf.v4.new_code_cell("""nulls = []
for table in ['Customers','Employees','Orders','Order Details','Products','Suppliers']:
    cols = [r[1] for r in con.execute(f'PRAGMA table_info(\\\"{table}\\\")')]
    n = con.execute(f'SELECT COUNT(*) FROM \\\"{table}\\\"').fetchone()[0]
    for col in cols:
        count = con.execute(f'SELECT COUNT(*) FROM \\\"{table}\\\" WHERE \\\"{col}\\\" IS NULL').fetchone()[0]
        if count: nulls.append({'table':table,'column':col,'missing':count,'rows':n,'missing_pct':round(100*count/n,2)})
display(pd.DataFrame(nulls))
"""))
cells.append(nbf.v4.new_code_cell("""quality = {
 'duplicate_order_ids': con.execute('SELECT COUNT(*) FROM (SELECT OrderID FROM Orders GROUP BY OrderID HAVING COUNT(*)>1)').fetchone()[0],
 'duplicate_order_line_keys': con.execute('SELECT COUNT(*) FROM (SELECT OrderID,ProductID FROM \\\"Order Details\\\" GROUP BY OrderID,ProductID HAVING COUNT(*)>1)').fetchone()[0],
 'duplicate_customer_company_groups': con.execute('SELECT COUNT(*) FROM (SELECT CompanyName FROM Customers GROUP BY CompanyName HAVING COUNT(*)>1)').fetchone()[0],
 'orphan_customer_refs': con.execute('SELECT COUNT(*) FROM Orders o LEFT JOIN Customers c USING(CustomerID) WHERE c.CustomerID IS NULL').fetchone()[0],
 'orphan_employee_refs': con.execute('SELECT COUNT(*) FROM Orders o LEFT JOIN Employees e USING(EmployeeID) WHERE e.EmployeeID IS NULL').fetchone()[0],
 'orphan_shipper_refs': con.execute('SELECT COUNT(*) FROM Orders o LEFT JOIN Shippers s ON s.ShipperID=o.ShipVia WHERE s.ShipperID IS NULL').fetchone()[0],
 'shipped_before_order': con.execute('SELECT COUNT(*) FROM Orders WHERE julianday(ShippedDate)<julianday(OrderDate)').fetchone()[0],
 'required_before_order': con.execute('SELECT COUNT(*) FROM Orders WHERE julianday(RequiredDate)<julianday(OrderDate)').fetchone()[0],
 'invalid_price_rows': con.execute('SELECT COUNT(*) FROM \\\"Order Details\\\" WHERE UnitPrice<0').fetchone()[0],
 'invalid_quantity_rows': con.execute('SELECT COUNT(*) FROM \\\"Order Details\\\" WHERE Quantity<=0').fetchone()[0],
 'invalid_discount_rows': con.execute('SELECT COUNT(*) FROM \\\"Order Details\\\" WHERE Discount<0 OR Discount>1').fetchone()[0],
 'unshipped_orders': con.execute('SELECT COUNT(*) FROM Orders WHERE ShippedDate IS NULL').fetchone()[0],
}
display(pd.Series(quality, name='observed issue count').to_frame())
"""))
cells.append(nbf.v4.new_markdown_cell("""## 5. Governance and privacy review

- **Customer table:** customer ID, company/contact names, postal addresses, location, phone and fax. Treat contact names and direct contact/location details as personal or potentially identifying information.
- **Employee table:** employee ID/name, date of birth, home phone, extension, address, photo and reporting line. Birth date, image and home-contact fields are particularly sensitive; restrict access.
- **Orders:** customer/employee IDs, consignee name and delivery address/location, shipper and dates can identify or profile people and organizations when joined.
- Apply least-privilege access, encryption in transit and at rest, redaction/masking in exports, retention/deletion limits, and documented purposes. Do not publish row-level contact fields.

## 6. Limitations and conclusion

This is an instructional sample dataset whose version contains 16,282 orders dated 2012–2023 and expanded order-line data. Currency and provenance of the expanded rows are not established in the source materials. The analysis therefore demonstrates SQL method and audit practice; it is not a forecast or real-company claim. Revalidate metrics on production data before action. See `report.md` for the full written assessment and recommendations.
"""))
nb['cells']=cells
path=ROOT/'notebooks'/'northwind_capstone.ipynb'
nbf.write(nb,path)
executed=NotebookClient(nb,timeout=240,kernel_name='python3',allow_errors=False).execute(cwd=str(ROOT))
nbf.write(executed,path)
print('Executed notebook written:',path)
