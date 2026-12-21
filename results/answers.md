# Answers and executable SQL

Run [the model](../sql/01_model.sql) first. The [12 queries](../sql/02_answers.sql) use delivered orders in IST. Amounts are INR. Q10 and Q11 use all raw records.

| No. | Question | Answer | Query |
|---|---|---|---|
| 01 | Delivered orders, all 16 weeks | delivered_orders = 316981 | <code>SELECT count(*) AS delivered_orders FROM delivered;</code> |
| 02 | Net GMV since launch, ranked (INR) | rank = 1, city = Bengaluru, net_gmv_inr = 32123771.74 / rank = 2, city = Mumbai, net_gmv_inr = 29164027.49 / rank = 3, city = Gurugram, net_gmv_inr = 17017372.66 / rank = 4, city = Hyderabad, net_gmv_inr = 16815852.52 | <code>SELECT rank() OVER (ORDER BY sum(net_gmv) DESC) AS rank,<br>       city, sum(net_gmv) AS net_gmv_inr<br>FROM post GROUP BY city ORDER BY rank;</code> |
| 03 | Night share since launch (%) | night_pct = 16.8904 | <code>SELECT round(100.0*count(*) FILTER (WHERE band='Night')/count(*),4)<br>       AS night_pct FROM post;</code> |
| 04 | Average gross order value (INR) | band = Night, aov_inr = 475.08 / band = Day, aov_inr = 575.30 | <code>SELECT band,round(avg(gmv),2) AS aov_inr<br>FROM post GROUP BY band ORDER BY band DESC;</code> |
| 05 | Delivered within the promised time (%) | band = Night, on_time_pct = 80.3122 / band = Day, on_time_pct = 66.5840 | <code>SELECT band,round(100.0*avg(on_time),4) AS on_time_pct<br>FROM post GROUP BY band ORDER BY band DESC;</code> |
| 06 | Contribution per order including every store-night (INR) | band = Night, cm_per_order_inr = -21.52 / band = Day, cm_per_order_inr = 97.17 | <code>SELECT band,round(sum(cm)/sum(n),2) AS cm_per_order_inr<br>FROM ledger GROUP BY band ORDER BY band DESC;</code> |
| 07 | City with lowest night contribution per order (INR) | city = Hyderabad, cm_per_order_inr = -52.14 | <code>SELECT city,round(sum(cm)/sum(n),2) AS cm_per_order_inr<br>FROM ledger WHERE band='Night'<br>GROUP BY city ORDER BY sum(cm)/sum(n) LIMIT 1;</code> |
| 08 | Night repeat rate among night customers (%) | repeaters = 7687, buyers = 8968, repeat_pct = 85.7159 | <code>WITH buyers AS (<br>  SELECT customer_id,count(*) AS n FROM post<br>  WHERE band='Night' GROUP BY customer_id<br>)<br>SELECT count(*) FILTER (WHERE n&gt;=2) AS repeaters,count(*) AS buyers,<br>       round(100.0*avg((n&gt;=2)::INT),4) AS repeat_pct FROM buyers;</code> |
| 09 | Refunded GMV as a share of gross GMV (%) | band = Night, refund_pct = 2.7188 / band = Day, refund_pct = 1.8104 | <code>SELECT band,round(100.0*sum(refund)/sum(gmv),4) AS refund_pct<br>FROM post GROUP BY band ORDER BY band DESC;</code> |
| 10 | Duplicate event rows removed before other exclusions | duplicates = 3702 | <code>SELECT count(*)-count(DISTINCT order_id) AS duplicates FROM raw_orders;</code> |
| 11 | UTC timestamps among all raw rows | utc_rows = 102224 | <code>SELECT count(*) AS utc_rows FROM raw_orders WHERE ends_with(created_at,'Z');</code> |
| 12 | Night orders per assigned user and relative lift (%) | free_delivery = 0.746706, control = 0.650129, lift_pct = 14.8550 | <code>WITH users AS (<br>  SELECT a.customer_id,a.experiment_group,count(p.order_id) AS n<br>  FROM assignment a LEFT JOIN post p<br>    ON a.customer_id=p.customer_id AND p.band='Night'<br>  GROUP BY 1,2<br>), rates AS (<br>  SELECT avg(n) FILTER (WHERE experiment_group='free_delivery') AS f,<br>         avg(n) FILTER (WHERE experiment_group='control') AS c FROM users<br>)<br>SELECT round(f,6) AS free_delivery,round(c,6) AS control,<br>       round(100*(f/c-1),4) AS lift_pct FROM rates;</code> |
