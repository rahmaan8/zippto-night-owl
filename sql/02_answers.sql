-- Q01 | Delivered orders, all 16 weeks
SELECT count(*) AS delivered_orders FROM delivered;

-- Q02 | Net GMV since launch, ranked (INR)
SELECT rank() OVER (ORDER BY sum(net_gmv) DESC) AS rank,
       city, sum(net_gmv) AS net_gmv_inr
FROM post GROUP BY city ORDER BY rank;

-- Q03 | Night share since launch (%)
SELECT round(100.0*count(*) FILTER (WHERE band='Night')/count(*),4)
       AS night_pct FROM post;

-- Q04 | Average gross order value (INR)
SELECT band,round(avg(gmv),2) AS aov_inr
FROM post GROUP BY band ORDER BY band DESC;

-- Q05 | Delivered within the promised time (%)
SELECT band,round(100.0*avg(on_time),4) AS on_time_pct
FROM post GROUP BY band ORDER BY band DESC;

-- Q06 | Contribution per order including every store-night (INR)
SELECT band,round(sum(cm)/sum(n),2) AS cm_per_order_inr
FROM ledger GROUP BY band ORDER BY band DESC;

-- Q07 | City with lowest night contribution per order (INR)
SELECT city,round(sum(cm)/sum(n),2) AS cm_per_order_inr
FROM ledger WHERE band='Night'
GROUP BY city ORDER BY sum(cm)/sum(n) LIMIT 1;

-- Q08 | Night repeat rate among night customers (%)
WITH buyers AS (
  SELECT customer_id,count(*) AS n FROM post
  WHERE band='Night' GROUP BY customer_id
)
SELECT count(*) FILTER (WHERE n>=2) AS repeaters,count(*) AS buyers,
       round(100.0*avg((n>=2)::INT),4) AS repeat_pct FROM buyers;

-- Q09 | Refunded GMV as a share of gross GMV (%)
SELECT band,round(100.0*sum(refund)/sum(gmv),4) AS refund_pct
FROM post GROUP BY band ORDER BY band DESC;

-- Q10 | Duplicate event rows removed before other exclusions
SELECT count(*)-count(DISTINCT order_id) AS duplicates FROM raw_orders;

-- Q11 | UTC timestamps among all raw rows
SELECT count(*) AS utc_rows FROM raw_orders WHERE ends_with(created_at,'Z');

-- Q12 | Night orders per assigned user and relative lift (%)
WITH users AS (
  SELECT a.customer_id,a.experiment_group,count(p.order_id) AS n
  FROM assignment a LEFT JOIN post p
    ON a.customer_id=p.customer_id AND p.band='Night'
  GROUP BY 1,2
), rates AS (
  SELECT avg(n) FILTER (WHERE experiment_group='free_delivery') AS f,
         avg(n) FILTER (WHERE experiment_group='control') AS c FROM users
)
SELECT round(f,6) AS free_delivery,round(c,6) AS control,
       round(100*(f/c-1),4) AS lift_pct FROM rates;
