"""Renew each device control independently, even if another router request stalls."""
from concurrent.futures import ThreadPoolExecutor
import os

from filters import Filters
from schedule import Weekly
from storage import DATA


if __name__ == "__main__":
    os.umask(0o077)
    with ThreadPoolExecutor(max_workers=2) as pool:
        tasks = [pool.submit(service.tick) for service in (Weekly(DATA), Filters(DATA))
                 if service.path.exists()]
        for task in tasks:
            task.result()
