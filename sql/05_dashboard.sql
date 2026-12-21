-- Exact distinct buyers and repeaters for each supported combination. Aggregate
-- once per customer in each cell, then suppress customer IDs from the export.
-- Run in three passes to bound memory. The Python runner replaces {geo}.
WITH buyer AS (
  SELECT {geo} AS area, coalesce(band,'All') AS period,
         coalesce(wk,0) AS week_no,coalesce(arm,'All') AS experiment,
         customer_id, count(*) AS n,sum(gmv) AS g,sum(refund) AS ref,
         sum(discount) AS d,sum(delivery_fee) AS f,sum(revenue) AS rev,
         sum(rider) AS r,sum(pack) AS pk,sum(store_alloc) AS fixed,
         sum(allocated_cm) AS m,sum(on_time) AS ot
  FROM post GROUP BY {geo},customer_id,CUBE(band,wk,arm)
)
SELECT area,period,week_no,experiment,sum(n) AS orders,count(*) AS buyers,
       count(*) FILTER (WHERE n>=2) AS repeaters,sum(ot) AS ontime,
       sum(g) AS gmv,sum(ref) AS refunds,sum(d) AS discount,sum(f) AS fee,
       sum(rev) AS revenue,sum(r) AS rider,sum(pk) AS packaging,
       round(sum(fixed),6) AS fixed,round(sum(m),6) AS cm
FROM buyer GROUP BY 1,2,3,4 ORDER BY 1,2,3,4;
