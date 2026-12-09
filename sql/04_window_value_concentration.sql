-- Q4 (WINDOW, NTILE + CTE): share of total value from the top 10% of users
WITH per_user AS (
  SELECT user_id, SUM(amount_kes) AS value_kes
  FROM transactions WHERE status = 'success' GROUP BY user_id
), ranked AS (
  SELECT user_id, value_kes, NTILE(10) OVER (ORDER BY value_kes DESC) AS decile FROM per_user
)
SELECT decile, COUNT(*) AS users, ROUND(SUM(value_kes)) AS value_kes,
       ROUND(SUM(value_kes) * 100.0 / SUM(SUM(value_kes)) OVER (), 1) AS pct_of_total_value
FROM ranked GROUP BY decile ORDER BY decile;
