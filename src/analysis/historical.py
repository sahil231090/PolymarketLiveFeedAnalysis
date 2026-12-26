
import duckdb

from config.settings import DATA_DIR, INSTRUMENT_ID


def load_metrics():

    path = (
        DATA_DIR
        / f"instrument_id={INSTRUMENT_ID}"
        / "**"
        / "metrics"
        / "*.parquet"
    )

    con = duckdb.connect()

    return con.execute("""
        SELECT
            AVG(imbalance_5) AS avg_imbalance,
            AVG(spread_bps) AS avg_spread,
            AVG(microprice_deviation) AS avg_microprice_deviation,
            MIN(mid) AS min_price,
            MAX(mid) AS max_price
        FROM read_parquet(?, union_by_name=true)
    """, [str(path)]).df()


if __name__ == "__main__":
    print(load_metrics())
