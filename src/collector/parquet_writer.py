import json
import time
from datetime import datetime, timezone

import pyarrow as pa
import pyarrow.parquet as pq

from config.settings import DATA_DIR, INSTRUMENT_ID
from src.orderbook.analytics import analyse_book


class DataCollector:
    def __init__(self):
        self.raw_events = []
        self.book_levels = []
        self.metrics = []
        self.current_hour = None
        self.last_sequence = None

    def add(self, message):
        event = json.loads(message)

        if event.get("ch") != f"book::{INSTRUMENT_ID}":
            return

        now = datetime.now(timezone.utc)
        hour = now.strftime("%Y-%m-%d-%H")

        if self.current_hour and hour != self.current_hour:
            self.save()

        self.current_hour = hour

        sequence = event.get("sq")
        sequence_delta = None

        if sequence is not None and self.last_sequence is not None:
            sequence_delta = sequence - self.last_sequence

        if sequence is not None:
            self.last_sequence = sequence

        calculated, levels = analyse_book(event["data"])

        if calculated is None:
            return

        exchange_ts = event.get("ts")
        event_ts = event.get("ets")
        timestamp = now.isoformat()

        self.raw_events.append({
            "received_at": timestamp,
            "instrument_id": INSTRUMENT_ID,
            "exchange_ts": exchange_ts,
            "event_ts": event_ts,
            "sequence": sequence,
            "payload": message,
        })

        self.metrics.append({
            "received_at": timestamp,
            "instrument_id": INSTRUMENT_ID,
            "exchange_ts": exchange_ts,
            "event_ts": event_ts,
            "sequence": sequence,
            "sequence_delta": sequence_delta,
            **calculated,
        })

        for level in levels:
            self.book_levels.append({
                "received_at": timestamp,
                "exchange_ts": exchange_ts,
                "sequence": sequence,
                **level,
            })

        print(
            f"MID={calculated['mid']:.5f} | "
            f"SPREAD={calculated['spread_bps']:.2f} bps | "
            f"OBI5={calculated['imbalance_5']:.3f} | "
            f"OBI20={calculated['imbalance_20']:.3f} | "
            f"MICROPRICE={calculated['microprice']:.5f}"
        )

    def write_parquet(self, rows, folder, prefix):
        if not rows:
            return

        date = self.current_hour[:10]
        hour = self.current_hour[11:13]
        path = (
            DATA_DIR
            / f"instrument_id={INSTRUMENT_ID}"
            / f"date={date}"
            / f"hour={hour}"
            / folder
        )
        path.mkdir(parents=True, exist_ok=True)

        filename = path / f"{prefix}_{time.time_ns()}.parquet"
        table = pa.Table.from_pylist(rows)
        pq.write_table(table, filename, compression="zstd")

        print(f"Saved {len(rows)} rows: {filename}")

    def save(self):
        if not self.raw_events:
            return

        self.write_parquet(self.raw_events, "raw", "events")
        self.write_parquet(self.metrics, "metrics", "metrics")
        self.write_parquet(self.book_levels, "levels", "levels")

        self.raw_events.clear()
        self.metrics.clear()
        self.book_levels.clear()