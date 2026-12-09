-- Q1 (JOIN): total value, fee revenue and active users by acquisition channel
SELECT u.channel,
       COUNT(DISTINCT u.user_id)                         AS users_signed_up,
       COUNT(DISTINCT t.user_id)                         AS users_ever_active,
       ROUND(SUM(t.amount_kes))                          AS total_value_kes,
       ROUND(SUM(t.fee_kes))                             AS fee_revenue_kes,
       ROUND(SUM(t.amount_kes) * 1.0 / COUNT(DISTINCT t.user_id)) AS value_per_active_user
FROM users u
LEFT JOIN transactions t ON t.user_id = u.user_id AND t.status = 'success'
GROUP BY u.channel
ORDER BY total_value_kes DESC;
