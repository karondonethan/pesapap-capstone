-- Q2 (GROUP BY + HAVING): channels whose 30-day retention beats the overall average.
-- Retained = >=1 successful txn on days 30-59 after signup. Only users with 60+ days of observation.
WITH flags AS (
  SELECT u.user_id, u.channel,
         MAX(CASE WHEN t.status = 'success'
                   AND julianday(t.txn_date) - julianday(u.signup_date) BETWEEN 30 AND 59 THEN 1 ELSE 0 END) AS retained_30d
  FROM users u
  LEFT JOIN transactions t ON t.user_id = u.user_id
  WHERE julianday('2026-06-30') - julianday(u.signup_date) >= 59
  GROUP BY u.user_id, u.channel
)
SELECT channel, COUNT(*) AS cohort_users, ROUND(AVG(retained_30d) * 100, 1) AS retention_30d_pct
FROM flags
GROUP BY channel
HAVING AVG(retained_30d) > (SELECT AVG(retained_30d) FROM flags)
ORDER BY retention_30d_pct DESC;
