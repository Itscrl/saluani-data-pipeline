-- Quantities are compared only within the same stock key and unit.
SELECT d.stock_date,b.business_name,m.market_name,p.product_name,d.unit_code,
       d.opening_quantity,d.net_quantity,d.closing_quantity,d.negative_stock,d.simulated_restock
FROM daily_stock d
JOIN dim_business b USING(business_id)
JOIN dim_market m USING(market_id)
JOIN dim_product p USING(product_id,unit_code)
ORDER BY d.stock_date,d.product_id;
