
import asyncio

from src.collector.websocket_client import main


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("Collector stopped")
