"""Typed staging and explicit synthetic dimensions in a local DuckDB file."""
import json
from pathlib import Path

from .contract import CATALOG


def initialize(connection):
    connection.execute("SET TimeZone='UTC'")
    connection.execute("CREATE TABLE IF NOT EXISTS raw_events(event_id VARCHAR PRIMARY KEY, fingerprint VARCHAR NOT NULL, payload JSON NOT NULL)")
    connection.execute("CREATE TABLE IF NOT EXISTS loaded_batches(batch_id VARCHAR PRIMARY KEY, source_sha256 VARCHAR NOT NULL, run_id VARCHAR NOT NULL)")


def sql_file(name):
    return Path(__file__).with_name("sql").joinpath(name).read_text(encoding="utf-8")


def stage(connection):
    connection.execute(sql_file("staging.sql"))


def dimensions(connection):
    connection.execute("CREATE OR REPLACE TABLE dim_business(business_id VARCHAR PRIMARY KEY, business_name VARCHAR NOT NULL)")
    connection.execute("CREATE OR REPLACE TABLE dim_market(market_id VARCHAR PRIMARY KEY, market_name VARCHAR NOT NULL)")
    connection.execute("CREATE OR REPLACE TABLE dim_product(product_id VARCHAR PRIMARY KEY, product_name VARCHAR NOT NULL, unit_code VARCHAR NOT NULL, restock_threshold DECIMAL(18,3) NOT NULL)")
    connection.executemany("INSERT INTO dim_business VALUES (?,?)", [(x["business_id"], x["business_name"]) for x in CATALOG["businesses"]])
    connection.executemany("INSERT INTO dim_market VALUES (?,?)", [(x["market_id"], x["market_name"]) for x in CATALOG["markets"]])
    connection.executemany("INSERT INTO dim_product VALUES (?,?,?,?)", [(x["product_id"], x["product_name"], x["unit_code"], x["restock_threshold"]) for x in CATALOG["products"]])
    connection.execute(sql_file("facts.sql"))
