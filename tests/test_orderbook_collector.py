import asyncio
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

import pyarrow.parquet as pq

from config.settings import INSTRUMENT_ID
from src.analysis import historical
from src.collector.parquet_writer import DataCollector
from src.collector import websocket_client
from src.orderbook.analytics import analyse_book


class OrderBookAnalyticsTests(unittest.TestCase):
    def test_analyse_book_sorts_levels_and_calculates_top_of_book(self):
        metrics, levels = analyse_book({
            "a": [["103", "4"], ["102", "1"]],
            "b": [["99", "3"], ["100", "2"]],
        })

        self.assertEqual(metrics["best_ask"], 102)
        self.assertEqual(metrics["best_bid"], 100)
        self.assertEqual(metrics["mid"], 101)
        self.assertAlmostEqual(metrics["imbalance_1"], 1 / 3)
        self.assertAlmostEqual(metrics["microprice"], 101 + 1 / 3)
        self.assertEqual(
            [(level["side"], level["rank"]) for level in levels],
            [("bid", 1), ("bid", 2), ("ask", 1), ("ask", 2)],
        )

    def test_analyse_book_returns_no_metrics_for_empty_side(self):
        self.assertEqual(analyse_book({"a": [], "b": [["100", "1"]]}), (None, []))


class DataCollectorTests(unittest.TestCase):
    def test_collector_imports_and_saves_parquet_data(self):
        collector = DataCollector()
        message = json.dumps({
            "ch": f"book::{INSTRUMENT_ID}",
            "sq": 10,
            "ts": 123,
            "ets": 124,
            "data": {
                "a": [["101", "1"]],
                "b": [["100", "2"]],
            },
        })
        collector.add(message)

        with tempfile.TemporaryDirectory() as temp_dir:
            with patch("src.collector.parquet_writer.DATA_DIR", Path(temp_dir)):
                with patch("src.analysis.historical.DATA_DIR", Path(temp_dir)):
                    collector.save()
                    metrics = historical.load_metrics()

            parquet_files = list(Path(temp_dir).rglob("*.parquet"))
            self.assertEqual(len(parquet_files), 3)
            self.assertEqual(
                {path.parent.name for path in parquet_files},
                {"raw", "metrics", "levels"},
            )
            self.assertEqual(collector.raw_events, [])
            self.assertEqual(collector.metrics, [])
            self.assertEqual(collector.book_levels, [])
            metrics_file = next(
                path for path in parquet_files if path.parent.name == "metrics"
            )
            self.assertEqual(pq.ParquetFile(metrics_file).metadata.num_rows, 1)
            self.assertAlmostEqual(metrics.loc[0, "avg_imbalance"], 1 / 3)


class WebSocketClientTests(unittest.IsolatedAsyncioTestCase):
    async def test_flushes_during_active_feed_and_saves_on_shutdown(self):
        class FakeSocket:
            async def send(self, message):
                return None

            async def recv(self):
                await asyncio.sleep(0.002)
                return "{}"

        class FakeConnection:
            async def __aenter__(self):
                return FakeSocket()

            async def __aexit__(self, exc_type, exc_value, traceback):
                return False

        collector = Mock()
        with patch.object(
            websocket_client,
            "DataCollector",
            return_value=collector,
        ):
            with patch.object(
                websocket_client.websockets,
                "connect",
                return_value=FakeConnection(),
            ):
                with patch.object(websocket_client, "FLUSH_INTERVAL", 0.02):
                    task = asyncio.create_task(websocket_client.main())
                    await asyncio.sleep(0.08)
                    periodic_saves = collector.save.call_count
                    task.cancel()
                    with self.assertRaises(asyncio.CancelledError):
                        await task

        self.assertGreater(periodic_saves, 0)
        self.assertGreater(collector.save.call_count, periodic_saves)


if __name__ == "__main__":
    unittest.main()
