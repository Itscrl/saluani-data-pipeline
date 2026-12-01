CREATE OR REPLACE TABLE stg_movements AS
SELECT event_id,
       payload->>'business_id' AS business_id,
       payload->>'market_id' AS market_id,
       payload->>'product_id' AS product_id,
       payload->>'unit_code' AS unit_code,
       payload->>'event_type' AS event_type,
       CAST(payload->>'quantity' AS DECIMAL(18,3)) AS quantity,
       CAST(payload->>'occurred_at' AS TIMESTAMPTZ) AS occurred_at,
       CAST(payload->>'received_at' AS TIMESTAMPTZ) AS received_at,
       CAST(timezone('Asia/Manila', CAST(payload->>'occurred_at' AS TIMESTAMPTZ)) AS DATE) AS movement_date,
       payload->>'source_batch_id' AS source_batch_id
FROM raw_events;
