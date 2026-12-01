CREATE OR REPLACE TABLE fct_stock_movement AS
SELECT s.*,
       CASE WHEN s.event_type IN ('sale','transfer_out','loss') THEN -s.quantity ELSE s.quantity END AS signed_quantity
FROM stg_movements s
JOIN dim_business b USING (business_id)
JOIN dim_market m USING (market_id)
JOIN dim_product p ON s.product_id=p.product_id AND s.unit_code=p.unit_code;
