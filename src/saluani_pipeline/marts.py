"""Rebuild affected date partitions with opening balances from full history."""
from .warehouse import sql_file


def rebuild_daily(connection, start=None, end=None):
    connection.execute(sql_file("daily.sql"))
    connection.execute("CREATE TABLE IF NOT EXISTS daily_stock AS SELECT * FROM rebuilt_daily WHERE false")
    minimum, maximum = connection.execute("SELECT min(stock_date),max(stock_date) FROM rebuilt_daily").fetchone()
    if minimum is None:
        return
    start, end = start or minimum, end or maximum
    if start > end:
        raise ValueError("Backfill start must be on or before end")
    connection.execute("DELETE FROM daily_stock WHERE stock_date BETWEEN ? AND ?", [start, end])
    connection.execute("INSERT INTO daily_stock SELECT * FROM rebuilt_daily WHERE stock_date BETWEEN ? AND ?", [start, end])
