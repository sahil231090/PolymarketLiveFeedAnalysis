
import asyncio
import json
import websockets

WS_URL = "wss://ws.perpetuals.polymarket.com/v1/ws"
INSTRUMENT_ID = 89

CHANNELS = [
    f"book::{INSTRUMENT_ID}",
    f"bbo::{INSTRUMENT_ID}",
    f"trades::{INSTRUMENT_ID}",
    f"tickers::{INSTRUMENT_ID}",
    f"klines::{INSTRUMENT_ID}::1m",
    f"statistics::{INSTRUMENT_ID}",
]


async def main():
    while True:
        try:
            async with websockets.connect(
                WS_URL,
                ping_interval=20,
                ping_timeout=20
            ) as ws:

                print("Connected to Polymarket Perps")

                subscription = {
                    "req": "sub",
                    "chs": CHANNELS
                }

                await ws.send(json.dumps(subscription))

                print("Subscribed to:")
                for channel in CHANNELS:
                    print(f"  - {channel}")

                async for message in ws:
                    try:
                        data = json.loads(message)
                        print(json.dumps(data, indent=2))

                    except json.JSONDecodeError:
                        print(message)

        except Exception as e:
            print(f"Connection error: {e}")
            print("Reconnecting in 5 seconds...")
            await asyncio.sleep(5)


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("Stopped")
