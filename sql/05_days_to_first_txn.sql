-- Q5 (JOIN + aggregate): days from signup to first successful transaction, by channel
WITH first_txn AS (
  SELECT user_id, MIN(txn_date) AS first_date FROM transactions WHERE status = 'success' GROUP BY user_id
)
SELECT u.channel, COUNT(*) AS activated_users,
       ROUND(AVG(julianday(f.first_date) - julianday(u.signup_date)), 1) AS avg_days_to_first_txn,
       ROUND(100.0 * SUM(julianday(f.first_date) - julianday(u.signup_date) <= 7) / COUNT(*), 1) AS pct_activated_in_7d
FROM users u JOIN first_txn f ON f.user_id = u.user_id
GROUP BY u.channel ORDER BY avg_days_to_first_txn;
