-- Team 4 Capstone: Northwind Data Quality & Governance Audit (SQLite)
-- Run with: sqlite3 data/northwind.db < sql/data_quality_audit.sql
-- These checks are read-only. NULL is not automatically a defect: interpret by field meaning.

-- A. Key completeness: required operational fields
SELECT
  SUM(CustomerID IS NULL) AS missing_customer_id,
  SUM(EmployeeID IS NULL) AS missing_employee_id,
  SUM(OrderDate IS NULL) AS missing_order_date,
  SUM(RequiredDate IS NULL) AS missing_required_date,
  SUM(ShippedDate IS NULL) AS missing_shipped_date,
  SUM(ShipVia IS NULL) AS missing_shipper
FROM Orders;

-- B. Missing customer contact/address fields (Fax is optional; report separately)
SELECT
  SUM(CompanyName IS NULL OR trim(CompanyName) = '') AS missing_company_name,
  SUM(ContactName IS NULL OR trim(ContactName) = '') AS missing_contact_name,
  SUM(Address IS NULL OR trim(Address) = '') AS missing_address,
  SUM(City IS NULL OR trim(City) = '') AS missing_city,
  SUM(Country IS NULL OR trim(Country) = '') AS missing_country,
  SUM(Phone IS NULL OR trim(Phone) = '') AS missing_phone,
  SUM(Fax IS NULL OR trim(Fax) = '') AS missing_fax
FROM Customers;

-- C. Duplicate primary-key candidates (expected result: zero rows)
SELECT OrderID, COUNT(*) AS row_count FROM Orders GROUP BY OrderID HAVING COUNT(*) > 1;
SELECT CustomerID, COUNT(*) AS row_count FROM Customers GROUP BY CustomerID HAVING COUNT(*) > 1;
SELECT ProductID, COUNT(*) AS row_count FROM Products GROUP BY ProductID HAVING COUNT(*) > 1;

-- D. Potential duplicate customer organizations; investigate before merging (not necessarily errors)
SELECT CompanyName, COUNT(*) AS records, GROUP_CONCAT(CustomerID) AS customer_ids
FROM Customers GROUP BY CompanyName HAVING COUNT(*) > 1;

-- E. Foreign-key orphan checks (expected result: all zeros)
SELECT
  SUM(c.CustomerID IS NULL) AS orphan_customer_refs,
  SUM(e.EmployeeID IS NULL) AS orphan_employee_refs,
  SUM(s.ShipperID IS NULL) AS orphan_shipper_refs
FROM Orders o
LEFT JOIN Customers c ON c.CustomerID = o.CustomerID
LEFT JOIN Employees e ON e.EmployeeID = o.EmployeeID
LEFT JOIN Shippers s ON s.ShipperID = o.ShipVia;

-- F. Date validity and order fulfillment status
SELECT
  SUM(julianday(ShippedDate) < julianday(OrderDate)) AS shipped_before_order,
  SUM(julianday(RequiredDate) < julianday(OrderDate)) AS required_before_order,
  SUM(ShippedDate IS NULL) AS unshipped_or_missing_status,
  SUM(ShippedDate IS NOT NULL AND julianday(ShippedDate) > julianday(RequiredDate)) AS shipped_late
FROM Orders;

-- G. Numeric plausibility for order lines
SELECT
  MIN(UnitPrice) AS min_unit_price, MAX(UnitPrice) AS max_unit_price,
  MIN(Quantity) AS min_quantity, MAX(Quantity) AS max_quantity,
  MIN(Discount) AS min_discount, MAX(Discount) AS max_discount,
  SUM(UnitPrice < 0) AS negative_price_rows,
  SUM(Quantity <= 0) AS nonpositive_quantity_rows,
  SUM(Discount < 0 OR Discount > 1) AS out_of_range_discount_rows
FROM "Order Details";

-- H. Country spelling/case/whitespace variation check for destination dimension
SELECT ShipCountry, COUNT(*) AS orders
FROM Orders
GROUP BY ShipCountry
ORDER BY ShipCountry;

-- I. Governance inventory (field groups, not row-level personal data)
-- Direct identifiers: Customers.CustomerID, CompanyName, ContactName, Phone, Fax, Address,
-- City, Region, PostalCode, Country; Employees.EmployeeID, names, HomePhone, Extension,
-- address/location, BirthDate, Photo, PhotoPath, ReportsTo.
-- Transaction/location data: Orders.CustomerID, EmployeeID, ShipName, ShipAddress, ShipCity,
-- ShipRegion, ShipPostalCode, ShipCountry, OrderDate, RequiredDate, ShippedDate.
-- Minimize, role-restrict, encrypt in transit/at rest, mask in exports, define retention,
-- and exclude photos, full addresses, contact information, DOB, and phone numbers from public reports.
