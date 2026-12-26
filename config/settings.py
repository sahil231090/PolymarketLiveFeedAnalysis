
from pathlib import Path

WS_URL = "wss://ws.perpetuals.polymarket.com/v1/ws"

INSTRUMENT_ID = 89

DATA_DIR = Path("data/polymarket")

FLUSH_INTERVAL = 60

DEPTH_LEVELS = [1, 5, 10, 20]

RECONNECT_DELAY = 5
