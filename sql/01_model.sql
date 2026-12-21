-- DuckDB. Run from the repository root after extracting v1.1 to raw/.
-- All money is INR. Preserve the incoming timestamp text and exact numeric fields.
SET threads=4;
CREATE OR REPLACE TABLE raw_orders AS
SELECT * FROM read_csv('raw/orders.csv', types={
  'created_at':'VARCHAR','gmv':'DECIMAL(14,2)','delivery_fee':'DECIMAL(14,2)',
  'discount':'DECIMAL(14,2)','delivered_minutes':'DOUBLE'});
CREATE OR REPLACE TABLE stores AS SELECT * FROM read_csv('raw/stores.csv');
CREATE OR REPLACE TABLE riders AS SELECT * FROM read_csv('raw/riders.csv');
CREATE OR REPLACE TABLE customers AS SELECT * FROM read_csv('raw/customers.csv');
CREATE OR REPLACE TABLE assignment AS SELECT * FROM read_csv('raw/experiment_assignment.csv');
CREATE OR REPLACE TABLE rates AS SELECT hour AS hr, rider_cost_per_order::DECIMAL(8,2) AS rider
FROM read_csv('raw/cost_rider_by_hour.csv');
CREATE OR REPLACE TABLE config AS
SELECT DATE '2026-09-28' AS launch, DATE '2026-11-23' AS end_exclusive,
       gross_margin_on_goods::DECIMAL(4,2) AS take_rate,
       packaging_cost_per_order::DECIMAL(8,2) AS pack,
       night_store_cost_per_store_per_night_inr::DECIMAL(10,2) AS nightly
FROM read_json_auto('raw/cost_sheet.json');

-- A Z marks UTC. Parse its wall clock and add the fixed India offset only once.
-- Store ID determines city. The audit checks the alias map and reference keys.
CREATE OR REPLACE TABLE normalised AS
SELECT o.* EXCLUDE (city), o.city AS city_raw, s.city, s.night_enabled,
       CASE WHEN ends_with(created_at,'Z')
            THEN strptime(created_at,'%Y-%m-%dT%H:%M:%SZ') + INTERVAL 330 MINUTE
            ELSE strptime(created_at,'%Y-%m-%d %H:%M:%S') END AS placed_ist
FROM raw_orders o LEFT JOIN stores s USING (store_id);
-- Prefer the app copy on ties. Economic fields and normalised times agree by ID.
-- Refund suffixes MUST survive this step.
CREATE OR REPLACE TABLE events AS
SELECT * FROM normalised QUALIFY row_number() OVER
  (PARTITION BY order_id ORDER BY source_system, city_raw, created_at)=1;
CREATE OR REPLACE TABLE refunds AS
SELECT regexp_replace(order_id,'-R$','') AS order_id, -sum(gmv) AS refund
FROM events WHERE NOT is_test AND status='REFUNDED' GROUP BY 1;
CREATE OR REPLACE TABLE delivered AS
SELECT e.order_id, e.customer_id, e.store_id, e.rider_id, e.city, e.night_enabled,
       e.placed_ist, e.placed_ist::DATE AS dt, hour(e.placed_ist) AS hr,
       CASE WHEN hour(e.placed_ist)<4 THEN 'Night' ELSE 'Day' END AS band,
       CASE WHEN hour(e.placed_ist)<4 THEN '00-04'
            WHEN hour(e.placed_ist)<6 THEN '04-06'
            WHEN hour(e.placed_ist)<22 THEN '06-22' ELSE '22-24' END AS slot,
       e.gmv, e.discount, e.delivery_fee, e.promo_code,
       e.promised_minutes, e.delivered_minutes,
       (e.delivered_minutes<=e.promised_minutes)::INT AS on_time,
       coalesce(f.refund,0) AS refund, e.gmv-coalesce(f.refund,0) AS net_gmv,
       a.experiment_group AS arm
FROM events e LEFT JOIN refunds f USING (order_id)
LEFT JOIN assignment a USING (customer_id)
WHERE e.status='DELIVERED' AND NOT e.is_test;

-- Calendar comes from the full observation window, never from refund timestamps.
CREATE OR REPLACE TABLE store_nights AS
WITH activity AS (
  SELECT store_id,dt,count(*) AS orders FROM delivered,config
  WHERE band='Night' AND dt>=launch AND dt<end_exclusive GROUP BY 1,2
)
SELECT s.city,s.store_id,d.dte::DATE AS dt,1+((d.dte::DATE-launch)//7) AS wk,
       c.nightly AS fixed_cost, coalesce(a.orders,0) AS orders
FROM stores s CROSS JOIN config c
CROSS JOIN LATERAL range(c.launch,c.end_exclusive,INTERVAL 1 DAY) d(dte)
LEFT JOIN activity a ON s.store_id=a.store_id AND d.dte=a.dt
WHERE s.night_enabled;

-- Cost sheet explicitly uses gross (pre-refund) GMV less discounts.
-- Refunds reduce net GMV. The results also show a return-adjusted sensitivity.
CREATE OR REPLACE TABLE post AS
WITH base AS (
  SELECT d.*,1+((d.dt-c.launch)//7) AS wk,
         c.take_rate*(d.gmv-d.discount)+d.delivery_fee AS revenue,
         r.rider,c.pack,c.take_rate,
         coalesce(sn.fixed_cost/nullif(sn.orders,0),0) AS store_alloc
  FROM delivered d CROSS JOIN config c
  LEFT JOIN rates r USING(hr)
  LEFT JOIN store_nights sn ON d.store_id=sn.store_id AND d.dt=sn.dt AND d.band='Night'
  WHERE d.dt>=c.launch AND d.dt<c.end_exclusive
)
SELECT *,revenue-rider-pack AS variable_cm,
       revenue-rider-pack-store_alloc AS allocated_cm
FROM base;

-- Charge all store-nights once. Q6/Q7 use this ledger, so an empty store-night
-- stays in total cost without creating a fictitious order or changing AOV.
CREATE OR REPLACE VIEW ledger AS
SELECT city,store_id,dt,wk,band,slot,1 AS n,gmv,refund,discount,delivery_fee,
       revenue,rider,pack,0 AS store_cost,variable_cm AS cm
FROM post
UNION ALL
SELECT city,store_id,dt,wk,'Night','00-04',0,0,0,0,0,0,0,0,fixed_cost,-fixed_cost
FROM store_nights;
