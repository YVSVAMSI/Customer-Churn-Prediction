-- =====================================================================
-- churn_analysis.sql
-- Descriptive / diagnostic SQL analysis of customer churn.
--
-- Target table: `customers` (created by sql/load_to_sqlite.py from
-- data/processed/churn_features.csv). Written for SQLite; window-function
-- queries also run unmodified on PostgreSQL / MySQL 8+ / SQL Server.
--
-- Run:
--   sqlite3 data/processed/churn.db < sql/churn_analysis.sql
-- =====================================================================


-- 1. Overall churn rate
SELECT
    COUNT(*)                                              AS total_customers,
    SUM(CASE WHEN Churn = 'Yes' THEN 1 ELSE 0 END)        AS churned_customers,
    ROUND(100.0 * SUM(CASE WHEN Churn = 'Yes' THEN 1 ELSE 0 END) / COUNT(*), 2) AS churn_rate_pct
FROM customers;


-- 2. Churn count and rate by gender
SELECT
    gender,
    COUNT(*)                                              AS total_customers,
    SUM(CASE WHEN Churn = 'Yes' THEN 1 ELSE 0 END)        AS churned_customers,
    ROUND(100.0 * SUM(CASE WHEN Churn = 'Yes' THEN 1 ELSE 0 END) / COUNT(*), 2) AS churn_rate_pct
FROM customers
GROUP BY gender;


-- 3. Churn rate by contract type
SELECT
    Contract,
    COUNT(*)                                              AS total_customers,
    ROUND(100.0 * SUM(CASE WHEN Churn = 'Yes' THEN 1 ELSE 0 END) / COUNT(*), 2) AS churn_rate_pct
FROM customers
GROUP BY Contract
ORDER BY churn_rate_pct DESC;


-- 4. Churn rate by internet service type
SELECT
    InternetService,
    COUNT(*)                                              AS total_customers,
    ROUND(100.0 * SUM(CASE WHEN Churn = 'Yes' THEN 1 ELSE 0 END) / COUNT(*), 2) AS churn_rate_pct
FROM customers
GROUP BY InternetService
ORDER BY churn_rate_pct DESC;


-- 5. Average monthly charges by churn status
SELECT
    Churn,
    ROUND(AVG(MonthlyCharges), 2)  AS avg_monthly_charges,
    ROUND(MIN(MonthlyCharges), 2)  AS min_monthly_charges,
    ROUND(MAX(MonthlyCharges), 2)  AS max_monthly_charges
FROM customers
GROUP BY Churn;


-- 6. Average tenure by churn status
SELECT
    Churn,
    ROUND(AVG(tenure), 1)  AS avg_tenure_months,
    ROUND(AVG(TotalCharges), 2) AS avg_total_charges
FROM customers
GROUP BY Churn;


-- 7. Churn rate by tenure category
SELECT
    TenureCategory,
    COUNT(*)                                              AS total_customers,
    ROUND(100.0 * SUM(CASE WHEN Churn = 'Yes' THEN 1 ELSE 0 END) / COUNT(*), 2) AS churn_rate_pct
FROM customers
GROUP BY TenureCategory
ORDER BY
    CASE TenureCategory
        WHEN '0-12' THEN 1 WHEN '13-24' THEN 2 WHEN '25-48' THEN 3 WHEN '49-72' THEN 4
    END;


-- 8. Churn rate by senior citizen status
SELECT
    CASE WHEN SeniorCitizen = 1 THEN 'Senior' ELSE 'Non-Senior' END AS customer_segment,
    COUNT(*)                                              AS total_customers,
    ROUND(100.0 * SUM(CASE WHEN Churn = 'Yes' THEN 1 ELSE 0 END) / COUNT(*), 2) AS churn_rate_pct
FROM customers
GROUP BY customer_segment;


-- 9. Churn rate by payment method
SELECT
    PaymentMethod,
    COUNT(*)                                              AS total_customers,
    ROUND(100.0 * SUM(CASE WHEN Churn = 'Yes' THEN 1 ELSE 0 END) / COUNT(*), 2) AS churn_rate_pct
FROM customers
GROUP BY PaymentMethod
ORDER BY churn_rate_pct DESC;


-- 10. State-wise churn rate (states with at least 200 customers)
SELECT
    State,
    COUNT(*)                                              AS total_customers,
    SUM(CASE WHEN Churn = 'Yes' THEN 1 ELSE 0 END)        AS churned_customers,
    ROUND(100.0 * SUM(CASE WHEN Churn = 'Yes' THEN 1 ELSE 0 END) / COUNT(*), 2) AS churn_rate_pct
FROM customers
GROUP BY State
HAVING COUNT(*) >= 200
ORDER BY churn_rate_pct DESC
LIMIT 10;


-- 11. Churn rate by number of subscribed add-on services
SELECT
    ServiceCount,
    COUNT(*)                                              AS total_customers,
    ROUND(100.0 * SUM(CASE WHEN Churn = 'Yes' THEN 1 ELSE 0 END) / COUNT(*), 2) AS churn_rate_pct
FROM customers
GROUP BY ServiceCount
ORDER BY ServiceCount;


-- 12. Monthly-charge quartiles (NTILE) and churn rate per quartile
WITH charge_quartiles AS (
    SELECT
        customerID,
        Churn,
        MonthlyCharges,
        NTILE(4) OVER (ORDER BY MonthlyCharges) AS charge_quartile
    FROM customers
)
SELECT
    charge_quartile,
    COUNT(*)                                              AS total_customers,
    ROUND(AVG(MonthlyCharges), 2)                         AS avg_monthly_charges,
    ROUND(100.0 * SUM(CASE WHEN Churn = 'Yes' THEN 1 ELSE 0 END) / COUNT(*), 2) AS churn_rate_pct
FROM charge_quartiles
GROUP BY charge_quartile
ORDER BY charge_quartile;


-- 13. Paperless billing vs churn
SELECT
    PaperlessBilling,
    COUNT(*)                                              AS total_customers,
    ROUND(100.0 * SUM(CASE WHEN Churn = 'Yes' THEN 1 ELSE 0 END) / COUNT(*), 2) AS churn_rate_pct
FROM customers
GROUP BY PaperlessBilling;


-- 14. MultipleLines vs churn
SELECT
    MultipleLines,
    COUNT(*)                                              AS total_customers,
    ROUND(100.0 * SUM(CASE WHEN Churn = 'Yes' THEN 1 ELSE 0 END) / COUNT(*), 2) AS churn_rate_pct
FROM customers
GROUP BY MultipleLines
ORDER BY churn_rate_pct DESC;


-- 15. TechSupport & OnlineSecurity combined effect on churn
SELECT
    TechSupport,
    OnlineSecurity,
    COUNT(*)                                              AS total_customers,
    ROUND(100.0 * SUM(CASE WHEN Churn = 'Yes' THEN 1 ELSE 0 END) / COUNT(*), 2) AS churn_rate_pct
FROM customers
GROUP BY TechSupport, OnlineSecurity
ORDER BY churn_rate_pct DESC;


-- 16. Contract x Internet Service cross-tab churn rate
SELECT
    Contract,
    InternetService,
    COUNT(*)                                              AS total_customers,
    ROUND(100.0 * SUM(CASE WHEN Churn = 'Yes' THEN 1 ELSE 0 END) / COUNT(*), 2) AS churn_rate_pct
FROM customers
GROUP BY Contract, InternetService
ORDER BY Contract, churn_rate_pct DESC;


-- 17. Dependents/Partner household structure vs churn
SELECT
    Partner,
    Dependents,
    COUNT(*)                                              AS total_customers,
    ROUND(100.0 * SUM(CASE WHEN Churn = 'Yes' THEN 1 ELSE 0 END) / COUNT(*), 2) AS churn_rate_pct
FROM customers
GROUP BY Partner, Dependents
ORDER BY churn_rate_pct DESC;


-- 18. Rank contract types by churn rate (window function over a pre-aggregated CTE)
WITH contract_churn AS (
    SELECT
        Contract,
        ROUND(100.0 * SUM(CASE WHEN Churn = 'Yes' THEN 1 ELSE 0 END) / COUNT(*), 2) AS churn_rate_pct
    FROM customers
    GROUP BY Contract
)
SELECT
    Contract,
    churn_rate_pct,
    RANK() OVER (ORDER BY churn_rate_pct DESC) AS churn_rank
FROM contract_churn
ORDER BY churn_rank;


-- 19. Distribution of tenure (min/max/avg/median approx via quartile) overall
SELECT
    MIN(tenure)                        AS min_tenure,
    MAX(tenure)                        AS max_tenure,
    ROUND(AVG(tenure), 1)              AS avg_tenure,
    (SELECT tenure FROM customers ORDER BY tenure LIMIT 1 OFFSET (SELECT COUNT(*) FROM customers) / 2) AS median_tenure_approx
FROM customers;


-- 20. Auto-payment vs manual payment churn comparison
SELECT
    CASE WHEN IsAutoPayment = 1 THEN 'Automatic Payment' ELSE 'Manual Payment' END AS payment_type,
    COUNT(*)                                              AS total_customers,
    ROUND(100.0 * SUM(CASE WHEN Churn = 'Yes' THEN 1 ELSE 0 END) / COUNT(*), 2) AS churn_rate_pct
FROM customers
GROUP BY payment_type;
