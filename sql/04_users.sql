-- One row per randomised unit, including people with zero orders.
WITH pre AS (
  SELECT customer_id,count(*) AS pre_orders,sum(gmv) AS pre_gmv
  FROM delivered,config WHERE dt<launch GROUP BY 1
), counts AS (
  SELECT customer_id,
    count(*) FILTER (WHERE band='Night') AS n,
    count(*) FILTER (WHERE band='Day') AS day_n,
    sum(gmv) FILTER (WHERE band='Night') AS g,
    sum(variable_cm) FILTER (WHERE band='Night') AS v,
    sum(allocated_cm) FILTER (WHERE band='Night') AS m,
    sum(variable_cm) AS all_v,
    sum(refund) FILTER (WHERE band='Night') AS refunds,
    count(*) FILTER (WHERE band='Night' AND wk=1) AS w1,
    count(*) FILTER (WHERE band='Night' AND wk=2) AS w2,
    count(*) FILTER (WHERE band='Night' AND wk=3) AS w3,
    count(*) FILTER (WHERE band='Night' AND wk=4) AS w4,
    count(*) FILTER (WHERE band='Night' AND wk=5) AS w5,
    count(*) FILTER (WHERE band='Night' AND wk=6) AS w6,
    count(*) FILTER (WHERE band='Night' AND wk=7) AS w7,
    count(*) FILTER (WHERE band='Night' AND wk=8) AS w8
  FROM post GROUP BY 1
)
SELECT a.customer_id,a.experiment_group AS arm,c.city,
       date_diff('day',signup_date,assigned_at) AS tenure,
       coalesce(pre_orders,0) AS pre_orders,coalesce(pre_gmv,0) AS pre_gmv,
       coalesce(n,0) AS n,coalesce(day_n,0) AS day_n,coalesce(g,0) AS g,
       coalesce(v,0) AS v,coalesce(m,0) AS m,coalesce(all_v,0) AS all_v,
       coalesce(refunds,0) AS refunds,coalesce(w1,0) AS w1,coalesce(w2,0) AS w2,
       coalesce(w3,0) AS w3,coalesce(w4,0) AS w4,coalesce(w5,0) AS w5,
       coalesce(w6,0) AS w6,coalesce(w7,0) AS w7,coalesce(w8,0) AS w8
FROM assignment a LEFT JOIN customers c USING(customer_id)
LEFT JOIN pre USING(customer_id) LEFT JOIN counts USING(customer_id)
ORDER BY a.customer_id;
