"""Warehouse assertions run inside the publication transaction."""


def check_quality(connection):
    counts = [connection.execute(f"SELECT count(*) FROM {name}").fetchall()[0][0]
              for name in ("raw_events", "stg_movements", "fct_stock_movement")]
    if len(set(counts)) != 1:
        raise ValueError("Dimension joins dropped movement rows")
    if connection.execute("SELECT count(*)-count(DISTINCT event_id) FROM fct_stock_movement").fetchall()[0][0]:
        raise ValueError("Duplicate fact key")
    if connection.execute("SELECT count(*) FROM daily_stock WHERE closing_quantity != opening_quantity+net_quantity").fetchall()[0][0]:
        raise ValueError("Daily balance reconciliation failed")
    if connection.execute("SELECT count(*) FROM (SELECT business_id,market_id,product_id,unit_code,stock_date,count(*) n FROM daily_stock GROUP BY ALL HAVING n!=1)").fetchall()[0][0]:
        raise ValueError("Duplicate daily stock grain")
    mismatch = connection.execute("""
        WITH totals AS (SELECT business_id,market_id,product_id,unit_code,sum(signed_quantity) quantity FROM fct_stock_movement GROUP BY ALL),
        latest AS (SELECT * FROM daily_stock QUALIFY row_number() OVER(PARTITION BY business_id,market_id,product_id,unit_code ORDER BY stock_date DESC)=1)
        SELECT count(*) FROM totals t FULL JOIN latest l USING(business_id,market_id,product_id,unit_code)
        WHERE t.quantity IS DISTINCT FROM l.closing_quantity
    """).fetchall()[0][0]
    if mismatch:
        raise ValueError("Closing balances disagree with movement totals")
    return dict(zip(("raw_rows", "staging_rows", "fact_rows"), counts))
