-- =====================================================================
-- business_queries.sql
-- Business-decision-oriented SQL analysis: revenue impact, customer
-- lifetime value, retention metrics, and high-risk customer targeting.
--
-- Target table: `customers` (created by sql/load_to_sqlite.py from
-- data/processed/churn_features.csv). Written for SQLite; window-function
-- queries also run unmodified on PostgreSQL / MySQL 8+ / SQL Server.
--
-- Run:
--   sqlite3 data/processed/churn.db < sql/business_queries.sql
-- =====================================================================


-- 1. Monthly recurring revenue (MRR) lost to churned customers
SELECT
    ROUND(SUM(CASE WHEN Churn = 'Yes' THEN MonthlyCharges ELSE 0 END), 2) AS mrr_lost_to_churn,
    ROUND(SUM(MonthlyCharges), 2)                                        AS total_mrr,
    ROUND(100.0 * SUM(CASE WHEN Churn = 'Yes' THEN MonthlyCharges ELSE 0 END)
          / SUM(MonthlyCharges), 2)                                     AS pct_mrr_lost
FROM customers;


-- 2. Estimated annualized revenue lost to churn
SELECT
    ROUND(SUM(CASE WHEN Churn = 'Yes' THEN MonthlyCharges ELSE 0 END) * 12, 2) AS annualized_revenue_lost
FROM customers;


-- 3. Historical revenue already collected from churned vs retained customers
SELECT
    Churn,
    COUNT(*)                           AS customers,
    ROUND(SUM(TotalCharges), 2)        AS total_historical_revenue,
    ROUND(AVG(TotalCharges), 2)        AS avg_customer_lifetime_revenue
FROM customers
GROUP BY Churn;


-- 4. Customer Lifetime Value (CLV) proxy by contract type
--    CLV_proxy = MonthlyCharges * avg expected tenure (ContractDurationMonths as a floor)
SELECT
    Contract,
    ROUND(AVG(MonthlyCharges), 2)                                   AS avg_monthly_charges,
    ROUND(AVG(MonthlyCharges) * AVG(ContractDurationMonths), 2)     AS avg_clv_proxy,
    ROUND(100.0 * SUM(CASE WHEN Churn='Yes' THEN 1 ELSE 0 END) / COUNT(*), 2) AS churn_rate_pct
FROM customers
GROUP BY Contract
ORDER BY avg_clv_proxy DESC;


-- 5. Retention rate by contract type (inverse of churn rate)
SELECT
    Contract,
    COUNT(*)                                                          AS total_customers,
    ROUND(100.0 - 100.0 * SUM(CASE WHEN Churn='Yes' THEN 1 ELSE 0 END) / COUNT(*), 2) AS retention_rate_pct
FROM customers
GROUP BY Contract
ORDER BY retention_rate_pct DESC;


-- 6. Top 10 states by revenue at risk (MRR from currently-churned customers)
SELECT
    State,
    COUNT(*)                                                         AS churned_customers,
    ROUND(SUM(MonthlyCharges), 2)                                    AS mrr_at_risk
FROM customers
WHERE Churn = 'Yes'
GROUP BY State
ORDER BY mrr_at_risk DESC
LIMIT 10;


-- 7. High-risk ACTIVE customers: month-to-month, low tenure, no tech support,
--    fiber optic -- the profile most correlated with churn (retention campaign target list)
SELECT
    customerID, State, tenure, MonthlyCharges, Contract, InternetService, TechSupport
FROM customers
WHERE Churn = 'No'
  AND Contract = 'Month-to-month'
  AND InternetService = 'Fiber optic'
  AND TechSupport = 'No'
  AND tenure <= 12
ORDER BY MonthlyCharges DESC
LIMIT 25;


-- 8. Revenue-weighted high-risk customer count and potential monthly revenue impact
SELECT
    COUNT(*)                                   AS high_risk_customers,
    ROUND(SUM(MonthlyCharges), 2)              AS potential_mrr_impact
FROM customers
WHERE Churn = 'No'
  AND Contract = 'Month-to-month'
  AND InternetService = 'Fiber optic'
  AND TechSupport = 'No'
  AND tenure <= 12;


-- 9. Cohort analysis: churn rate by signup year
SELECT
    substr(SignupDate, 1, 4)                                          AS signup_year,
    COUNT(*)                                                          AS total_customers,
    ROUND(100.0 * SUM(CASE WHEN Churn='Yes' THEN 1 ELSE 0 END) / COUNT(*), 2) AS churn_rate_pct
FROM customers
GROUP BY signup_year
ORDER BY signup_year;


-- 10. Retention metrics summary (overall business KPIs)
SELECT
    COUNT(*)                                                          AS total_customers,
    SUM(CASE WHEN Churn = 'No' THEN 1 ELSE 0 END)                     AS active_customers,
    SUM(CASE WHEN Churn = 'Yes' THEN 1 ELSE 0 END)                    AS churned_customers,
    ROUND(100.0 * SUM(CASE WHEN Churn='No' THEN 1 ELSE 0 END) / COUNT(*), 2)  AS retention_rate_pct,
    ROUND(AVG(CASE WHEN Churn = 'No' THEN tenure END), 1)             AS avg_tenure_active_customers,
    ROUND(AVG(MonthlyCharges), 2)                                     AS avg_monthly_charges
FROM customers;


-- 11. Service-bundle adoption vs revenue and churn (are bundled customers stickier?)
SELECT
    ServiceCount,
    COUNT(*)                                                          AS total_customers,
    ROUND(AVG(MonthlyCharges), 2)                                     AS avg_monthly_charges,
    ROUND(100.0 * SUM(CASE WHEN Churn='Yes' THEN 1 ELSE 0 END) / COUNT(*), 2) AS churn_rate_pct
FROM customers
GROUP BY ServiceCount
ORDER BY ServiceCount;


-- 12. Rank each state's active customers by monthly spend to find top accounts
--     at risk of churn if service quality slips (window function)
SELECT customerID, State, MonthlyCharges, state_rank
FROM (
    SELECT
        customerID, State, MonthlyCharges,
        RANK() OVER (PARTITION BY State ORDER BY MonthlyCharges DESC) AS state_rank
    FROM customers
    WHERE Churn = 'No'
)
WHERE state_rank <= 3
ORDER BY State, state_rank;


-- 13. Churn rate by tenure decile (finer-grained than TenureCategory bucket)
WITH deciles AS (
    SELECT
        customerID, Churn, tenure,
        NTILE(10) OVER (ORDER BY tenure) AS tenure_decile
    FROM customers
)
SELECT
    tenure_decile,
    COUNT(*)                                                          AS total_customers,
    ROUND(AVG(tenure), 1)                                             AS avg_tenure,
    ROUND(100.0 * SUM(CASE WHEN Churn='Yes' THEN 1 ELSE 0 END) / COUNT(*), 2) AS churn_rate_pct
FROM deciles
GROUP BY tenure_decile
ORDER BY tenure_decile;


-- 14. Revenue retained vs revenue at risk, by contract type
SELECT
    Contract,
    ROUND(SUM(CASE WHEN Churn = 'No'  THEN MonthlyCharges ELSE 0 END), 2) AS mrr_retained,
    ROUND(SUM(CASE WHEN Churn = 'Yes' THEN MonthlyCharges ELSE 0 END), 2) AS mrr_lost
FROM customers
GROUP BY Contract
ORDER BY mrr_lost DESC;


-- 15. "Save list": highest-value active customers with 2+ high-risk signals
--     (month-to-month OR electronic-check payment) AND above-median spend
SELECT
    customerID, State, Contract, PaymentMethod, MonthlyCharges, tenure
FROM customers
WHERE Churn = 'No'
  AND (Contract = 'Month-to-month' OR PaymentMethod = 'Electronic check')
  AND MonthlyCharges > (SELECT AVG(MonthlyCharges) FROM customers)
ORDER BY MonthlyCharges DESC
LIMIT 25;


-- 16. Average number of services by churn status (engagement proxy)
SELECT
    Churn,
    ROUND(AVG(ServiceCount), 2)        AS avg_service_count,
    ROUND(AVG(TotalServiceScore), 2)   AS avg_total_service_score
FROM customers
GROUP BY Churn;


-- 17. Long-term customer (>=24 months) churn rate vs newer customers
SELECT
    CASE WHEN IsLongTermCustomer = 1 THEN 'Long-term (24m+)' ELSE 'Newer (<24m)' END AS customer_type,
    COUNT(*)                                                          AS total_customers,
    ROUND(100.0 * SUM(CASE WHEN Churn='Yes' THEN 1 ELSE 0 END) / COUNT(*), 2) AS churn_rate_pct,
    ROUND(SUM(MonthlyCharges), 2)                                     AS total_mrr
FROM customers
GROUP BY customer_type;


-- 18. Percent of total revenue represented by the top 10% of spenders
WITH ranked AS (
    SELECT MonthlyCharges, NTILE(10) OVER (ORDER BY MonthlyCharges DESC) AS spend_decile
    FROM customers
)
SELECT
    ROUND(100.0 * SUM(CASE WHEN spend_decile = 1 THEN MonthlyCharges ELSE 0 END)
          / SUM(MonthlyCharges), 2) AS pct_revenue_from_top_10pct_spenders
FROM ranked;


-- 19. Paperless billing + electronic check combination (highest-churn payment profile)
SELECT
    PaperlessBilling,
    PaymentMethod,
    COUNT(*)                                                          AS total_customers,
    ROUND(100.0 * SUM(CASE WHEN Churn='Yes' THEN 1 ELSE 0 END) / COUNT(*), 2) AS churn_rate_pct
FROM customers
WHERE PaymentMethod = 'Electronic check'
GROUP BY PaperlessBilling, PaymentMethod;


-- 20. Executive summary: single-row business dashboard KPI set
SELECT
    (SELECT COUNT(*) FROM customers)                                            AS total_customers,
    (SELECT ROUND(100.0*SUM(CASE WHEN Churn='Yes' THEN 1 ELSE 0 END)/COUNT(*),2) FROM customers) AS churn_rate_pct,
    (SELECT ROUND(SUM(MonthlyCharges),2) FROM customers)                        AS total_mrr,
    (SELECT ROUND(SUM(CASE WHEN Churn='Yes' THEN MonthlyCharges ELSE 0 END),2) FROM customers) AS mrr_at_risk,
    (SELECT ROUND(AVG(tenure),1) FROM customers WHERE Churn='No')               AS avg_tenure_active,
    (SELECT ROUND(AVG(TotalCharges),2) FROM customers)                          AS avg_customer_ltv_to_date;
