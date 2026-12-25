"""Watches the machine over OPC UA and saves what happens.

python monitor.py           watch until Ctrl+C
python monitor.py --report  show the downtime so far
"""

import argparse
import asyncio
import logging
import time

from asyncua import Client, ua

from history import History
from machine import NAMESPACE, URL, State

RETRY_SECONDS = 3


class Handler:
    """asyncua calls datachange_notification each time the server reports a new value."""

    def __init__(self, history: History):
        self.history = history

    def datachange_notification(self, node, value, data) -> None:
        state = State(value).name
        self.history.add(time.time(), state)
        print(f"{time.strftime('%H:%M:%S')}  {state}", flush=True)


async def watch_once(history: History, url: str) -> None:
    """Connects and watches. Raises an error when the connection is lost."""
    async with Client(url, timeout=3) as client:
        index = await client.get_namespace_index(NAMESPACE)
        machine = await client.nodes.objects.get_child_from_string(f"{index}:Machine")
        state = await machine.get_child_from_string(f"{index}:State")
        # The server tells us about changes, so we don't have to keep asking.
        subscription = await client.create_subscription(200, Handler(history))
        await subscription.subscribe_data_change(state)
        while True:
            await client.check_connection()
            await asyncio.sleep(0.5)


async def watch(history: History, url: str = URL) -> None:
    while True:
        try:
            await watch_once(history, url)
        except (OSError, asyncio.TimeoutError, ua.UaError) as error:
            if history.last_state() != "OFFLINE":
                history.add(time.time(), "OFFLINE")
                print(f"connection lost or not possible: {type(error).__name__}", flush=True)
            await asyncio.sleep(RETRY_SECONDS)


def print_report(history: History) -> None:
    report = history.report(until=time.time())
    if report.availability is None:
        print("nothing recorded yet")
        return
    print(f"running   {report.running:8.0f} s")
    print(f"stopped   {report.stopped:8.0f} s")
    print(f"fault     {report.fault:8.0f} s  ({report.faults} times)")
    print(f"offline   {report.offline:8.0f} s  (not counted)")
    print(f"availability {report.availability:.1%}")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--report", action="store_true")
    parser.add_argument("--database", default="history.db")
    arguments = parser.parse_args()
    logging.getLogger("asyncua").setLevel(logging.CRITICAL)  # we print connection problems ourselves
    history = History(arguments.database)
    try:
        if arguments.report:
            print_report(history)
        else:
            asyncio.run(watch(history))
    except KeyboardInterrupt:
        pass
    finally:
        if not arguments.report and history.last_state() != "OFFLINE":
            history.add(time.time(), "OFFLINE")  # we stop watching, so the time after this is unknown
        history.close()


if __name__ == "__main__":
    main()
