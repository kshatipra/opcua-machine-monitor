"""Saves every state change in SQLite and works out the downtime from it."""

import sqlite3
from dataclasses import dataclass

from machine import State

CREATE_TABLE = """
CREATE TABLE IF NOT EXISTS state_changes (
    time  REAL NOT NULL,     -- seconds since 1970
    state TEXT NOT NULL      -- a machine state, or OFFLINE when the connection is lost
)
"""


@dataclass
class Report:
    running: float   # seconds
    fault: float
    stopped: float
    offline: float
    faults: int

    @property
    def availability(self) -> float | None:
        """Running time divided by all the time we know about. Offline time is left out."""
        known = self.running + self.fault + self.stopped
        return self.running / known if known else None


class History:
    def __init__(self, path: str):
        self.connection = sqlite3.connect(path)
        self.connection.execute(CREATE_TABLE)

    def close(self) -> None:
        self.connection.close()

    def add(self, time: float, state: str) -> None:
        with self.connection:
            self.connection.execute("INSERT INTO state_changes VALUES (?, ?)", (time, state))

    def last_state(self) -> str | None:
        row = self.connection.execute(
            "SELECT state FROM state_changes ORDER BY rowid DESC LIMIT 1").fetchone()
        return row[0] if row else None

    def report(self, until: float) -> Report:
        rows = self.connection.execute(
            "SELECT time, state FROM state_changes ORDER BY time, rowid").fetchall()
        seconds = {name: 0.0 for name in [*State.__members__, "OFFLINE"]}
        faults = 0
        # Each state lasts until the next change. The last one lasts until now.
        ends = [time for time, _ in rows[1:]] + [until]
        for (start, state), end in zip(rows, ends):
            seconds[state] += max(0.0, end - start)
            faults += state == "FAULT"
        return Report(seconds["RUNNING"], seconds["FAULT"], seconds["STOPPED"],
                      seconds["OFFLINE"], faults)
