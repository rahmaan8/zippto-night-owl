"""Executable data-quality and margin checks for the v1.1 extract."""
import pandas as pd

def audit(c,out):
    def val(sql): return c.execute(sql).fetchone()[0]
    def count(t,where='true'): return val('SELECT count(*) FROM '+t+' WHERE '+where)
    rows=[]
    def check(name,observed,expected=0):
        assert observed==expected,(name,observed,expected)
        rows.append([name,observed,expected])
    def export(sql,name):
        c.execute(sql).df().to_csv(out/(name+'.csv'),index=False)
    check('Raw records',count('raw_orders'),340249)
    for table,key in [('stores','store_id'),('customers','customer_id'),('riders','rider_id'),
                      ('assignment','customer_id'),('rates','hr')]:
        check(table+' null or repeated keys',val(f'SELECT count(*)-count(DISTINCT {key}) FROM {table}'))
    check('Unassigned or missing customer records',count('customers c FULL JOIN assignment a USING(customer_id)',
                                                       'a.customer_id IS NULL OR c.customer_id IS NULL'))
    check('Incorrect date or arm',count('assignment,config',"""assigned_at<>launch OR
          experiment_group NOT IN ('control','free_delivery')"""))
    check('Users assigned',count('assignment'),42000)
    check('Unknown timezone markers',count('normalised',"""source_system NOT IN ('app','legacy_pos')
          OR (source_system='legacy_pos')<>ends_with(created_at,'Z') OR placed_ist IS NULL"""))
    check('Unmatched store or rider city',count('normalised n LEFT JOIN riders r USING(rider_id)',
                                              'n.city IS NULL OR r.city IS DISTINCT FROM n.city'))
    check('Non-test customer city mismatches',count('normalised n LEFT JOIN customers c USING(customer_id)',
                                                  'NOT is_test AND c.city IS DISTINCT FROM n.city'))
    check('Duplicate financial, logistics or time conflicts',val("""SELECT count(*) FROM
         (SELECT order_id FROM (SELECT DISTINCT * EXCLUDE (source_system,created_at,city_raw)
          FROM normalised) GROUP BY order_id HAVING count(*)>1)"""))
    check('Unique business event keys',count('events'),336547)
    check('Invalid refund sign, suffix, customer, store or parent',count(
        """events r LEFT JOIN delivered d ON regexp_replace(r.order_id,'-R$','')=d.order_id""",
        """r.status='REFUNDED' AND (r.gmv>=0 OR NOT ends_with(r.order_id,'-R') OR d.order_id IS NULL
         OR r.customer_id<>d.customer_id OR r.store_id<>d.store_id)"""))
    check('Refund exceeds GMV or missing delivery inputs',count('delivered',
        '''refund>gmv OR gmv<=0 OR discount<0 OR discount>gmv OR arm IS NULL
        OR delivered_minutes IS NULL OR promised_minutes IS NULL OR delivered_minutes<0'''))
    check('Delivery IDs',val('SELECT count(DISTINCT order_id) FROM delivered'),316981)
    check('Pre-launch night deliveries',count('delivered,config',"dt<launch AND band='Night'"))
    check('Post-launch rows',count('post'),173726)
    check('Invalid night store or missing tariff',count('post',"(band='Night' AND NOT night_enabled) OR rider IS NULL"))
    check('Night fee violations',count('post',"""band='Night' AND
         ((arm='control' AND delivery_fee<>25) OR (arm='free_delivery' AND delivery_fee<>0))"""))
    check('Store-nights in calendar',count('store_nights'),896)
    check('Night fixed cost',val('SELECT sum(fixed_cost) FROM store_nights'),2060800)
    check('Unallocated fixed cost excluding empty nights',val("""SELECT round(
         (SELECT sum(store_alloc) FROM post)-(SELECT sum(fixed_cost) FROM store_nights WHERE orders>0),2)"""))
    check('Pre vs post reconciliation',count('delivered,config','dt<launch')+count('post'),count('delivered'))
    check('No event loss',count('events','is_test')+count('events',"NOT is_test AND status='CANCELLED'")+
          count('events',"NOT is_test AND status='REFUNDED'")+count('delivered'),count('events'))
    pd.DataFrame(rows,columns=['check','actual','expected']).to_csv(out/'checks.csv',index=False)
    n=count('raw_orders')
    quality=[]
    def step(name,affected,remove,action):
        nonlocal n
        after=n-affected if remove else n
        quality.append([name,n,affected,after,action])
        n=after
    step('UTC',count('normalised',"ends_with(created_at,'Z')"),False,'Add 05:30 to UTC only, keep app wall time')
    step('City',count('normalised','city_raw<>city'),False,'Map store_id to canonical city. Keep raw label for audit')
    step('Duplicate event IDs',n-count('events'),True,'Keep one normalised event per full order_id, including -R')
    step('Tests',count('events','is_test'),True,'Exclude flagged events')
    step('Cancellations',count('events',"NOT is_test AND status='CANCELLED'"),True,'Exclude from delivery base')
    step('Refund events',count('events',"NOT is_test AND status='REFUNDED'"),True,'Sum negative GMV by parent and attach to delivery')
    step('Pre-launch deliveries',count('delivered,config','dt<launch'),True,'Retain as baseline only')
    pd.DataFrame(quality,columns=['step','before','affected','after','action']).to_csv(out/'quality.csv',index=False)
    export("""SELECT city,city_raw, count(*) AS raw_rows,(city_raw<>city) AS changed
          FROM normalised GROUP BY 1,2 ORDER BY 1,2""",'aliases')
    export("""SELECT status,is_test,count(*) AS raw_rows,count(DISTINCT order_id) AS distinct_ids,
          count(*)-count(DISTINCT order_id) AS duplicates FROM raw_orders GROUP BY 1,2 ORDER BY 1,2""",'duplicates')
    export("""SELECT (SELECT count(*) FROM raw_orders)-(SELECT count(*) FROM (SELECT DISTINCT * FROM raw_orders)) AS exact_duplicates,
        count(*) FILTER (WHERE placed_ist::DATE<>created_at::TIMESTAMP::DATE) AS moved_date,
        count(*) FILTER (WHERE (hour(placed_ist)<4)<>(hour(created_at::TIMESTAMP)<4)) AS moved_band,
        count(*) FILTER (WHERE (placed_ist>=launch)<>(created_at::TIMESTAMP>=launch)) AS moved_launch,
        (SELECT count(*) FROM events WHERE status='REFUNDED' AND placed_ist>=(SELECT end_exclusive FROM config)) AS late_refunds,
        (SELECT count(*) FROM store_nights WHERE orders=0) AS empty_nights,
        (SELECT count(*) FROM raw_orders WHERE is_test) AS raw_tests,
        (SELECT count(*) FROM raw_orders WHERE delivered_minutes IS NULL) AS null_minutes,
        (SELECT count(*) FROM raw_orders WHERE promo_code IS NULL) AS null_promo
        FROM normalised CROSS JOIN config""",'diagnostics')
    export("""SELECT city,store_id,count(*) AS store_nights,sum(orders) AS deliveries,
        min(orders) AS min_deliveries, sum(fixed_cost) AS fixed_inr,
        count(*) FILTER (WHERE orders=0) AS empty_nights FROM store_nights GROUP BY 1,2 ORDER BY 1,2""",'store_calendar')
