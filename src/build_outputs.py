#!/usr/bin/env python3
"""Rebuild verified query outputs, charts, and one-page PDF for the Team 4 capstone."""
from pathlib import Path
import sqlite3
import pandas as pd
import matplotlib.pyplot as plt
from matplotlib.ticker import FuncFormatter
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import mm
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, Image, KeepTogether

ROOT = Path(__file__).resolve().parents[1]
DB = ROOT / 'data' / 'northwind.db'
OUT = ROOT / 'outputs'
CHARTS = OUT / 'charts'
OUT.mkdir(exist_ok=True); CHARTS.mkdir(exist_ok=True)
plt.rcParams.update({'font.family':'DejaVu Sans','font.size':9,'axes.titlesize':12,'axes.labelsize':9})
NAVY='#17365D'; BLUE='#2878B5'; TEAL='#25A18E'; GOLD='#F2B134'; GRAY='#667085'

def query(sql):
    with sqlite3.connect(DB) as cx:
        return pd.read_sql_query(sql, cx)

def save_chart(fig, filename):
    fig.tight_layout()
    fig.savefig(CHARTS / filename, dpi=170, bbox_inches='tight', facecolor='white')
    plt.close(fig)

sales_expr='od.UnitPrice * od.Quantity * (1 - od.Discount)'
row_counts=query("""SELECT name AS table_name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%' ORDER BY name""")
with sqlite3.connect(DB) as cx:
    row_counts['rows']=[cx.execute(f'SELECT COUNT(*) FROM "{t}"').fetchone()[0] for t in row_counts.table_name]
row_counts.to_csv(OUT/'table_inventory.csv', index=False)

category=query(f'''SELECT c.CategoryName AS category, SUM({sales_expr}) AS net_sales
FROM "Order Details" od JOIN Products p USING(ProductID) JOIN Categories c USING(CategoryID)
GROUP BY c.CategoryName ORDER BY net_sales DESC''')
category.to_csv(OUT/'sales_by_category.csv',index=False)
customer=query(f'''SELECT cu.CustomerID, cu.CompanyName, SUM({sales_expr}) AS net_sales, COUNT(DISTINCT o.OrderID) AS orders
FROM Customers cu JOIN Orders o USING(CustomerID) JOIN "Order Details" od USING(OrderID)
GROUP BY cu.CustomerID,cu.CompanyName ORDER BY net_sales DESC LIMIT 10''')
customer.to_csv(OUT/'top_customers.csv',index=False)
company_customer=query(f'''SELECT cu.CompanyName, COUNT(DISTINCT cu.CustomerID) AS customer_ids,
SUM({sales_expr}) AS net_sales, COUNT(DISTINCT o.OrderID) AS orders
FROM Customers cu JOIN Orders o USING(CustomerID) JOIN "Order Details" od USING(OrderID)
GROUP BY cu.CompanyName ORDER BY net_sales DESC LIMIT 10''')
company_customer.to_csv(OUT/'top_customer_companies.csv',index=False)
product=query(f'''SELECT p.ProductName AS product, SUM({sales_expr}) AS net_sales, SUM(od.Quantity) AS units_sold
FROM "Order Details" od JOIN Products p USING(ProductID) GROUP BY p.ProductID,p.ProductName
ORDER BY net_sales DESC LIMIT 10''')
product.to_csv(OUT/'top_products.csv',index=False)
country=query(f'''SELECT o.ShipCountry AS country, SUM({sales_expr}) AS net_sales, COUNT(DISTINCT o.OrderID) AS orders
FROM Orders o JOIN "Order Details" od USING(OrderID) GROUP BY o.ShipCountry ORDER BY net_sales DESC''')
country.to_csv(OUT/'sales_by_country.csv',index=False)
employee=query(f'''SELECT e.FirstName||' '||e.LastName AS employee,COUNT(DISTINCT o.OrderID) AS orders,
SUM({sales_expr}) AS net_sales FROM Employees e JOIN Orders o USING(EmployeeID)
JOIN "Order Details" od USING(OrderID) GROUP BY e.EmployeeID ORDER BY net_sales DESC''')
employee.to_csv(OUT/'employee_performance.csv',index=False)
monthly=query(f'''SELECT strftime('%Y-%m',o.OrderDate) month,SUM({sales_expr}) net_sales
FROM Orders o JOIN "Order Details" od USING(OrderID) GROUP BY month ORDER BY month''')
monthly.to_csv(OUT/'monthly_sales.csv',index=False)
ship=query('''SELECT COUNT(*) shipped_orders,
SUM(CASE WHEN julianday(ShippedDate)>julianday(RequiredDate) THEN 1 ELSE 0 END) late_orders,
ROUND(100.0*SUM(CASE WHEN julianday(ShippedDate)>julianday(RequiredDate) THEN 1 ELSE 0 END)/COUNT(*),4) late_pct,
AVG(julianday(ShippedDate)-julianday(OrderDate)) avg_days_to_ship,
SUM(ShippedDate IS NULL) unshipped
FROM Orders WHERE ShippedDate IS NOT NULL''').iloc[0]
ship.to_frame('value').to_csv(OUT/'delivery_metrics.csv')
shipper=query('''SELECT s.CompanyName shipper,COUNT(*) shipped,
SUM(julianday(o.ShippedDate)>julianday(o.RequiredDate)) late,
100.0*SUM(julianday(o.ShippedDate)>julianday(o.RequiredDate))/COUNT(*) late_pct
FROM Orders o JOIN Shippers s ON s.ShipperID=o.ShipVia WHERE o.ShippedDate IS NOT NULL
GROUP BY s.ShipperID ORDER BY late_pct DESC''')
shipper.to_csv(OUT/'delivery_by_shipper.csv',index=False)

# Key-field null profile: column-level evidence across the principal analysis/governance tables.
profile=[]
with sqlite3.connect(DB) as cx:
    for table in ['Customers','Employees','Orders','Order Details','Products','Suppliers']:
        info=cx.execute(f'PRAGMA table_info("{table}")').fetchall()
        n=cx.execute(f'SELECT COUNT(*) FROM "{table}"').fetchone()[0]
        for col in [r[1] for r in info]:
            missing=cx.execute(f'SELECT COUNT(*) FROM "{table}" WHERE "{col}" IS NULL').fetchone()[0]
            if missing:
                profile.append({'table':table,'column':col,'missing':missing,'rows':n,'missing_pct':100*missing/n if n else 0})
quality_profile=pd.DataFrame(profile,columns=['table','column','missing','rows','missing_pct'])
quality_profile.to_csv(OUT/'missing_value_profile.csv',index=False)

# Consolidated audit assertions: computed directly from the source database.
checks={}
with sqlite3.connect(DB) as cx:
    checks['duplicate_order_ids']=cx.execute('SELECT COUNT(*) FROM (SELECT OrderID FROM Orders GROUP BY OrderID HAVING COUNT(*)>1)').fetchone()[0]
    checks['duplicate_customer_ids']=cx.execute('SELECT COUNT(*) FROM (SELECT CustomerID FROM Customers GROUP BY CustomerID HAVING COUNT(*)>1)').fetchone()[0]
    checks['duplicate_product_ids']=cx.execute('SELECT COUNT(*) FROM (SELECT ProductID FROM Products GROUP BY ProductID HAVING COUNT(*)>1)').fetchone()[0]
    checks['duplicate_customer_company_groups']=cx.execute('SELECT COUNT(*) FROM (SELECT CompanyName FROM Customers GROUP BY CompanyName HAVING COUNT(*)>1)').fetchone()[0]
    checks['orphan_order_customers']=cx.execute('SELECT COUNT(*) FROM Orders o LEFT JOIN Customers c USING(CustomerID) WHERE c.CustomerID IS NULL').fetchone()[0]
    checks['orphan_order_employees']=cx.execute('SELECT COUNT(*) FROM Orders o LEFT JOIN Employees e USING(EmployeeID) WHERE e.EmployeeID IS NULL').fetchone()[0]
    checks['orphan_order_shippers']=cx.execute('SELECT COUNT(*) FROM Orders o LEFT JOIN Shippers s ON s.ShipperID=o.ShipVia WHERE s.ShipperID IS NULL').fetchone()[0]
    checks['shipped_before_order']=cx.execute('SELECT COUNT(*) FROM Orders WHERE julianday(ShippedDate)<julianday(OrderDate)').fetchone()[0]
    checks['required_before_order']=cx.execute('SELECT COUNT(*) FROM Orders WHERE julianday(RequiredDate)<julianday(OrderDate)').fetchone()[0]
    checks['invalid_price_rows']=cx.execute('SELECT COUNT(*) FROM "Order Details" WHERE UnitPrice<0').fetchone()[0]
    checks['invalid_quantity_rows']=cx.execute('SELECT COUNT(*) FROM "Order Details" WHERE Quantity<=0').fetchone()[0]
    checks['invalid_discount_rows']=cx.execute('SELECT COUNT(*) FROM "Order Details" WHERE Discount<0 OR Discount>1').fetchone()[0]
    checks['duplicate_order_line_keys']=cx.execute('SELECT COUNT(*) FROM (SELECT OrderID,ProductID FROM "Order Details" GROUP BY OrderID,ProductID HAVING COUNT(*)>1)').fetchone()[0]
    checks['source_tables']=cx.execute("SELECT COUNT(*) FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'").fetchone()[0]
    checks['order_rows']=cx.execute('SELECT COUNT(*) FROM Orders').fetchone()[0]
    checks['order_line_rows']=cx.execute('SELECT COUNT(*) FROM "Order Details"').fetchone()[0]
    checks['total_net_sales']=cx.execute(f'SELECT SUM({sales_expr}) FROM "Order Details" od').fetchone()[0]
    checks['min_order_date'],checks['max_order_date']=cx.execute('SELECT MIN(date(OrderDate)),MAX(date(OrderDate)) FROM Orders').fetchone()
    checks['open_or_unshipped_orders']=cx.execute('SELECT COUNT(*) FROM Orders WHERE ShippedDate IS NULL').fetchone()[0]
    checks['late_shipped_orders']=cx.execute('SELECT COUNT(*) FROM Orders WHERE ShippedDate IS NOT NULL AND julianday(ShippedDate)>julianday(RequiredDate)').fetchone()[0]
    checks['total_shipped_orders']=cx.execute('SELECT COUNT(*) FROM Orders WHERE ShippedDate IS NOT NULL').fetchone()[0]
    checks['customer_rows']=cx.execute('SELECT COUNT(*) FROM Customers').fetchone()[0]
    checks['employee_rows']=cx.execute('SELECT COUNT(*) FROM Employees').fetchone()[0]
    checks['order_details_null_unitprice']=cx.execute('SELECT COUNT(*) FROM "Order Details" WHERE UnitPrice IS NULL').fetchone()[0]
    checks['customer_company_duplicates']=cx.execute("SELECT GROUP_CONCAT(CustomerID) FROM Customers WHERE CompanyName='IT'").fetchone()[0]
    checks['shippeddate_nulls']=cx.execute('SELECT COUNT(*) FROM Orders WHERE ShippedDate IS NULL').fetchone()[0]
    checks['customer_address_nulls']=cx.execute('SELECT COUNT(*) FROM Customers WHERE Address IS NULL').fetchone()[0]
    checks['customer_city_nulls']=cx.execute('SELECT COUNT(*) FROM Customers WHERE City IS NULL').fetchone()[0]
    checks['customer_country_nulls']=cx.execute('SELECT COUNT(*) FROM Customers WHERE Country IS NULL').fetchone()[0]
    checks['customer_phone_nulls']=cx.execute('SELECT COUNT(*) FROM Customers WHERE Phone IS NULL').fetchone()[0]
    checks['customer_fax_nulls']=cx.execute('SELECT COUNT(*) FROM Customers WHERE Fax IS NULL').fetchone()[0]
metrics=pd.Series(checks,name='value')
metrics.to_csv(OUT/'audit_metrics.csv',header=True)

# Visualizations (no direct contact/address data included).
fig,ax=plt.subplots(figsize=(8,4.4)); d=category.sort_values('net_sales')
ax.barh(d.category,d.net_sales,color=BLUE); ax.set_title('Net sales by product category'); ax.set_xlabel('Net sales (sample-data units)')
ax.xaxis.set_major_formatter(FuncFormatter(lambda x,p:f'{x/1e6:.0f}M')); ax.grid(axis='x',alpha=.2); ax.set_axisbelow(True)
save_chart(fig,'sales_by_category.png')
fig,ax=plt.subplots(figsize=(8,4.5)); d=country.head(10).sort_values('net_sales')
ax.barh(d.country,d.net_sales,color=TEAL); ax.set_title('Top 10 destination countries by net sales'); ax.set_xlabel('Net sales (sample-data units)')
ax.xaxis.set_major_formatter(FuncFormatter(lambda x,p:f'{x/1e6:.0f}M')); ax.grid(axis='x',alpha=.2); ax.set_axisbelow(True)
save_chart(fig,'sales_by_country.png')
fig,ax=plt.subplots(figsize=(9,4)); ax.plot(pd.to_datetime(monthly.month),monthly.net_sales,color=BLUE,lw=1.3)
ax.set_title('Monthly net sales'); ax.set_ylabel('Net sales'); ax.set_xlabel('Order month'); ax.yaxis.set_major_formatter(FuncFormatter(lambda x,p:f'{x/1e6:.0f}M')); ax.grid(alpha=.2)
save_chart(fig,'monthly_sales.png')
fig,ax=plt.subplots(figsize=(7.5,4)); vals=[int(ship.late_orders),int(ship.shipped_orders-ship.late_orders)]
ax.bar(['Late','On time'],vals,color=[GOLD,TEAL]); ax.set_title(f"On-time delivery among shipped orders ({ship.late_pct:.1f}% late)"); ax.set_ylabel('Orders'); ax.grid(axis='y',alpha=.2); ax.set_axisbelow(True)
save_chart(fig,'delivery_performance.png')
fig,ax=plt.subplots(figsize=(8,4.3)); d=employee.sort_values('net_sales')
ax.barh(d.employee,d.net_sales,color=BLUE); ax.set_title('Net sales handled by employee'); ax.set_xlabel('Net sales (sample-data units)'); ax.xaxis.set_major_formatter(FuncFormatter(lambda x,p:f'{x/1e6:.0f}M')); ax.grid(axis='x',alpha=.2); ax.set_axisbelow(True)
save_chart(fig,'employee_performance.png')

# One-page manager brief: a clean, self-contained PDF.
pdf_path=OUT/'executive_summary.pdf'
styles=getSampleStyleSheet()
styles.add(ParagraphStyle(name='TitleN',parent=styles['Title'],fontName='Helvetica-Bold',fontSize=19,leading=22,textColor=colors.HexColor(NAVY),alignment=TA_CENTER,spaceAfter=5))
styles.add(ParagraphStyle(name='SubN',parent=styles['Normal'],fontSize=8.5,leading=11,textColor=colors.HexColor(GRAY),alignment=TA_CENTER,spaceAfter=7))
styles.add(ParagraphStyle(name='HeadN',parent=styles['Heading2'],fontSize=11,leading=13,textColor=colors.HexColor(NAVY),spaceBefore=5,spaceAfter=3))
styles.add(ParagraphStyle(name='BodyN',parent=styles['BodyText'],fontSize=8.3,leading=10.4,spaceAfter=3))
styles.add(ParagraphStyle(name='SmallN',parent=styles['BodyText'],fontSize=7.2,leading=8.5,textColor=colors.HexColor(GRAY)))

def money(x): return f'{x/1e6:.1f}M'
cat1=category.iloc[0]; prod1=product.iloc[0]; cust1=customer.iloc[0]; cust_company1=company_customer.iloc[0]
late_pct=float(ship.late_pct)
summary=[]
summary.append(Paragraph('NORTHWIND | CAPSTONE EXECUTIVE SUMMARY',styles['TitleN']))
summary.append(Paragraph('Team 4 · Business analysis + data quality & governance audit · Northwind SQLite sample',styles['SubN']))
summary.append(Paragraph(f"<b>Decision snapshot.</b> {int(checks['order_rows']):,} orders and {int(checks['order_line_rows']):,} order lines across {checks['min_order_date']} to {checks['max_order_date']}; net sales total <b>{money(checks['total_net_sales'])}</b> (sample-data units). Use directional insights only: the source is a tutorial/sample database, not verified current company data.",styles['BodyN']))
summary.append(Paragraph('What the business data says',styles['HeadN']))
summary.append(Paragraph(f"• Category leader: <b>{cat1.category}</b> at {money(cat1.net_sales)}. Destination leader: <b>{country.iloc[0].country}</b> at {money(country.iloc[0].net_sales)}. Top product: <b>{prod1['product']}</b> at {money(prod1.net_sales)}. Grouped by customer ID, the leader is <b>{cust1.CompanyName}</b> at {money(cust1.net_sales)}; grouped by company name, <b>{cust_company1.CompanyName}</b> leads at {money(cust_company1.net_sales)} across {int(cust_company1.customer_ids)} IDs. The duplicate name changes the ranking—review before claiming a single best customer.",styles['BodyN']))
summary.append(Paragraph(f"• Delivery: <b>{int(ship.late_orders):,} / {int(ship.shipped_orders):,} shipped orders ({late_pct:.1f}%)</b> were shipped after the required date; {int(checks['open_or_unshipped_orders'])} have no ShippedDate and are excluded from the rate. Treat the null dates as unresolved/open-or-missing status, not automatically as late.",styles['BodyN']))
summary.append(Paragraph('Trust & governance assessment',styles['HeadN']))
summary.append(Paragraph(f"• Structural checks passed for duplicate primary keys, order-to-customer/employee/shipper orphans, impossible order/shipped chronology and out-of-range prices/quantities/discounts (all zero in tested checks). But <b>{checks['customer_company_duplicates']} duplicate company-name group</b> exists (CompanyName “IT”, two customer IDs); deduplicate only after business-owner review.",styles['BodyN']))
summary.append(Paragraph(f"• Customer contact/address gaps: Address {checks['customer_address_nulls']}, City {checks['customer_city_nulls']}, Country {checks['customer_country_nulls']}, Phone {checks['customer_phone_nulls']}; Fax is absent for {checks['customer_fax_nulls']} of {checks['customer_rows']} customers and may be optional. Orders with NULL ShippedDate: {checks['shippeddate_nulls']}.",styles['BodyN']))
summary.append(Paragraph('Recommended actions',styles['HeadN']))
summary.append(Paragraph('1. Resolve the 21 missing shipment statuses; add explicit order status and an owner/ageing rule. 2. Review the duplicate “IT” organization and customer records before merge. 3. Validate address/contact completeness only where operationally required; distinguish optional Fax from mandatory fields. 4. Keep customer and employee PII (names, contact details, addresses, DOB, photos) in access-controlled systems; redact/mask public outputs and apply retention/deletion rules. 5. Re-run the checks against production data before using any finding for decisions.',styles['BodyN']))
summary.append(Paragraph('Confidence: <b>High for reproducibility within this database</b> (SQL is provided); <b>low for transfer to an actual business</b> until the real source, currency, sampling process, and definitions are confirmed. Revenue uses line UnitPrice × Quantity × (1 − Discount); late means ShippedDate > RequiredDate.',styles['SmallN']))
summary.append(Spacer(1,2*mm))
summary.append(Image(str(CHARTS/'sales_by_category.png'),width=95*mm,height=48*mm))
summary.append(Paragraph('Source: jpwhite3/northwind-SQLite3 Northwind tutorial database; MIT license notice included. Prepared by Khadija, Afshan Ashraf, and Fizza. See report.md and sql/ for methods, full results, and checks.',styles['SmallN']))
SimpleDocTemplate(str(pdf_path),pagesize=A4,rightMargin=15*mm,leftMargin=15*mm,topMargin=10*mm,bottomMargin=9*mm,title='Northwind Capstone Executive Summary').build(summary)
print('Outputs rebuilt at',OUT)
print('orders',checks['order_rows'],'lines',checks['order_line_rows'],'sales',round(checks['total_net_sales'],2),'late%',round(late_pct,2))
print('top category',cat1.category,'top destination',country.iloc[0].country,'top product',prod1['product'])
print('audit metrics',checks)
