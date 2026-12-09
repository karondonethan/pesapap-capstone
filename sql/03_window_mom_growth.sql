-- Q3 (WINDOW, LAG): month-over-month growth in successful transaction value and active users
WITH monthly AS (
  SELECT substr(txn_date, 1, 7) AS month, SUM(amount_kes) AS value_kes, COUNT(DISTINCT user_id) AS mau
  FROM transactions WHERE status = 'success'
  GROUP BY month
)
SELECT month, ROUND(value_kes) AS value_kes, mau,
       ROUND((value_kes - LAG(value_kes) OVER (ORDER BY month)) * 100.0 / LAG(value_kes) OVER (ORDER BY month), 1) AS value_mom_pct,
       ROUND((mau - LAG(mau) OVER (ORDER BY month)) * 100.0 / LAG(mau) OVER (ORDER BY month), 1)                   AS mau_mom_pct
FROM monthly ORDER BY month;
