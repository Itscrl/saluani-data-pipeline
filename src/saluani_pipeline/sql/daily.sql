CREATE OR REPLACE TEMP TABLE rebuilt_daily AS
WITH keys AS (
    SELECT business_id, market_id, product_id, unit_code, min(movement_date) AS first_day
    FROM fct_stock_movement GROUP BY ALL
), calendar AS (
    SELECT k.business_id,k.market_id,k.product_id,k.unit_code,CAST(d.day AS DATE) AS stock_date
    FROM keys k,
    LATERAL generate_series(k.first_day,(SELECT max(movement_date) FROM fct_stock_movement),INTERVAL 1 DAY) d(day)
), net AS (
    SELECT business_id,market_id,product_id,unit_code,movement_date AS stock_date,sum(signed_quantity) AS net_quantity
    FROM fct_stock_movement GROUP BY ALL
), balances AS (
    SELECT c.*,CAST(coalesce(n.net_quantity,0) AS DECIMAL(18,3)) AS net_quantity,
      CAST(sum(coalesce(n.net_quantity,0)) OVER (PARTITION BY c.business_id,c.market_id,c.product_id,c.unit_code ORDER BY c.stock_date ROWS UNBOUNDED PRECEDING) AS DECIMAL(18,3)) AS closing_quantity
    FROM calendar c LEFT JOIN net n USING (business_id,market_id,product_id,unit_code,stock_date)
)
SELECT b.*,CAST(closing_quantity-net_quantity AS DECIMAL(18,3)) AS opening_quantity,
       closing_quantity < 0 AS negative_stock,
       closing_quantity < p.restock_threshold AS simulated_restock
FROM balances b JOIN dim_product p USING (product_id,unit_code);
