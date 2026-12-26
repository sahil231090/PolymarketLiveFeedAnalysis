
import asyncio
import json
import websockets

from config.settings import (
    WS_URL,
    INSTRUMENT_ID,
    FLUSH_INTERVAL,
    RECONNECT_DELAY
)

from src.collector.parquet_writer import DataCollector


async def main():

    collector = DataCollector()

    try:
        while True:
            try:
                async with websockets.connect(
                    WS_URL,
                    ping_interval=20,
                    ping_timeout=20
                ) as ws:

                    print("Connected to Polymarket")

                    await ws.send(json.dumps({
                        "req": "sub",
                        "chs": [
                            f"book::{INSTRUMENT_ID}"
                        ]
                    }))

                    loop = asyncio.get_running_loop()
                    last_flush = loop.time()

                    while True:
                        timeout = max(
                            0,
                            FLUSH_INTERVAL - (loop.time() - last_flush)
                        )

                        try:
                            message = await asyncio.wait_for(
                                ws.recv(),
                                timeout=timeout
                            )
                            collector.add(message)
                        except asyncio.TimeoutError:
                            collector.save()
                            last_flush = loop.time()

            except Exception as e:
                print(f"Connection error: {e}")

                collector.save()

                await asyncio.sleep(RECONNECT_DELAY)
    finally:
        collector.save()
