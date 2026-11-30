-- Team 4 Capstone: Northwind Business Analysis (SQLite)
-- Net sales = UnitPrice * Quantity * (1 - Discount); monetary values are sample-data units.
-- Run with: sqlite3 data/northwind.db < sql/business_analysis.sql

-- 1. Table inventory / row counts
SELECT 'Categories' AS table_name, COUNT(*) AS rows FROM Categories UNION ALL
SELECT 'Customers', COUNT(*) FROM Customers UNION ALL
SELECT 'Employees', COUNT(*) FROM Employees UNION ALL
SELECT 'Orders', COUNT(*) FROM Orders UNION ALL
SELECT 'Order Details', COUNT(*) FROM "Order Details" UNION ALL
SELECT 'Products', COUNT(*) FROM Products UNION ALL
SELECT 'Suppliers', COUNT(*) FROM Suppliers UNION ALL
SELECT 'Shippers', COUNT(*) FROM Shippers UNION ALL
SELECT 'Territories', COUNT(*) FROM Territories UNION ALL
SELECT 'Regions', COUNT(*) FROM Regions UNION ALL
SELECT 'EmployeeTerritories', COUNT(*) FROM EmployeeTerritories UNION ALL
SELECT 'CustomerCustomerDemo', COUNT(*) FROM CustomerCustomerDemo UNION ALL
SELECT 'CustomerDemographics', COUNT(*) FROM CustomerDemographics
ORDER BY table_name;

-- 2. Coverage of order dates
SELECT MIN(date(OrderDate)) AS first_order_date,
       MAX(date(OrderDate)) AS last_order_date,
       COUNT(*) AS orders
FROM Orders;

-- 3. Net sales and category contribution
SELECT c.CategoryName,
       ROUND(SUM(od.UnitPrice * od.Quantity * (1 - od.Discount)), 2) AS net_sales,
       ROUND(100.0 * SUM(od.UnitPrice * od.Quantity * (1 - od.Discount)) /
         (SELECT SUM(UnitPrice * Quantity * (1 - Discount)) FROM "Order Details"), 2) AS sales_share_pct
FROM "Order Details" od
JOIN Products p ON p.ProductID = od.ProductID
JOIN Categories c ON c.CategoryID = p.CategoryID
GROUP BY c.CategoryName
ORDER BY net_sales DESC;

-- 4. Top 10 customers by net sales (customer-level table; do not publish contact details)
SELECT cu.CustomerID, cu.CompanyName,
       ROUND(SUM(od.UnitPrice * od.Quantity * (1 - od.Discount)), 2) AS net_sales,
       COUNT(DISTINCT o.OrderID) AS order_count
FROM Customers cu
JOIN Orders o ON o.CustomerID = cu.CustomerID
JOIN "Order Details" od ON od.OrderID = o.OrderID
GROUP BY cu.CustomerID, cu.CompanyName
ORDER BY net_sales DESC
LIMIT 10;

-- 5.1 Company-name rollup. Compare with the CustomerID-level result above:
-- duplicate CompanyName values can merge distinct customer records and change the ranking.
SELECT cu.CompanyName,
       COUNT(DISTINCT cu.CustomerID) AS customer_ids,
       ROUND(SUM(od.UnitPrice * od.Quantity * (1 - od.Discount)), 2) AS net_sales,
       COUNT(DISTINCT o.OrderID) AS order_count
FROM Customers cu
JOIN Orders o ON o.CustomerID = cu.CustomerID
JOIN "Order Details" od ON od.OrderID = o.OrderID
GROUP BY cu.CompanyName
ORDER BY net_sales DESC
LIMIT 10;

-- 5. Top 10 products by net sales
SELECT p.ProductName,
       ROUND(SUM(od.UnitPrice * od.Quantity * (1 - od.Discount)), 2) AS net_sales,
       SUM(od.Quantity) AS units_sold
FROM "Order Details" od
JOIN Products p ON p.ProductID = od.ProductID
GROUP BY p.ProductID, p.ProductName
ORDER BY net_sales DESC
LIMIT 10;

-- 6. Sales by destination country
SELECT o.ShipCountry,
       ROUND(SUM(od.UnitPrice * od.Quantity * (1 - od.Discount)), 2) AS net_sales,
       COUNT(DISTINCT o.OrderID) AS orders
FROM Orders o
JOIN "Order Details" od ON od.OrderID = o.OrderID
GROUP BY o.ShipCountry
ORDER BY net_sales DESC;

-- 7. Employee performance: results are descriptive, not a causal or effort-adjusted ranking
SELECT e.EmployeeID, e.FirstName || ' ' || e.LastName AS employee_name,
       COUNT(DISTINCT o.OrderID) AS orders_handled,
       ROUND(SUM(od.UnitPrice * od.Quantity * (1 - od.Discount)), 2) AS net_sales
FROM Employees e
JOIN Orders o ON o.EmployeeID = e.EmployeeID
JOIN "Order Details" od ON od.OrderID = o.OrderID
GROUP BY e.EmployeeID, employee_name
ORDER BY net_sales DESC;

-- 8. Delivery performance. Late means shipped strictly after RequiredDate;
-- unshipped orders are excluded from the shipped-order late-rate denominator.
SELECT COUNT(*) AS shipped_orders,
       SUM(CASE WHEN julianday(ShippedDate) > julianday(RequiredDate) THEN 1 ELSE 0 END) AS late_orders,
       ROUND(100.0 * SUM(CASE WHEN julianday(ShippedDate) > julianday(RequiredDate) THEN 1 ELSE 0 END) / COUNT(*), 2) AS late_rate_pct,
       ROUND(AVG(julianday(ShippedDate) - julianday(OrderDate)), 2) AS avg_order_to_ship_days
FROM Orders
WHERE ShippedDate IS NOT NULL;

-- 9. Monthly net sales trend
SELECT strftime('%Y-%m', o.OrderDate) AS order_month,
       ROUND(SUM(od.UnitPrice * od.Quantity * (1 - od.Discount)), 2) AS net_sales
FROM Orders o JOIN "Order Details" od ON od.OrderID = o.OrderID
GROUP BY order_month ORDER BY order_month;
