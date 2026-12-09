import os

URL = os.environ["MEGHDUT_URL"]
TOKEN = os.environ["MEGHDUT_TOKEN"]
CONCURRENCY = int(os.environ.get("DELIVERY_CONCURRENCY", "4"))
HOLD_ALERT = os.environ.get("DELIVERY_HOLD_ALERT_EMAIL", "")
