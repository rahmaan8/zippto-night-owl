-- Use count of actual deliveries as denominator. Every cost is a positive deduction.
SELECT coalesce(city,'All') AS city,coalesce(band,'All') AS band,
       coalesce(slot,'All') AS slot,sum(n) AS orders,sum(gmv) AS gmv,
       sum(refund) AS refunds,sum(gmv-refund) AS net_gmv,sum(discount) AS discounts,
       sum(delivery_fee) AS fees,sum(revenue) AS revenue,sum(rider) AS rider,
       sum(pack) AS packaging,sum(store_cost) AS store_cost,sum(cm) AS cm,
       sum(gmv)/sum(n) AS aov,sum(discount)/sum(n) AS discount_po,
       sum(delivery_fee)/sum(n) AS fee_po,sum(revenue)/sum(n) AS revenue_po,
       sum(rider)/sum(n) AS rider_po,sum(pack)/sum(n) AS packaging_po,
       sum(store_cost)/sum(n) AS fixed_po,sum(cm+store_cost)/sum(n) AS variable_po,
       sum(cm)/sum(n) AS cm_po,
       sum(cm-refund*(SELECT take_rate FROM config))/sum(n) AS cm_po_net_of_refunds
FROM ledger
GROUP BY GROUPING SETS ((),(city),(band),(city,band),(band,slot),(city,band,slot))
HAVING sum(n)>0 ORDER BY 1,2,3;
