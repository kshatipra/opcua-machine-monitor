"""Real OPC UA traffic between the server and the monitor, on this computer."""

import asyncio
import socket

from history import History
from machine import Machine, MachineServer, State
from monitor import watch


def free_url():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return f"opc.tcp://127.0.0.1:{s.getsockname()[1]}/machine"


async def wait_for_state(history, state):
    async with asyncio.timeout(15):
        while history.last_state() != state:
            await asyncio.sleep(0.05)


def test_monitor_records_fault_and_lost_connection():
    async def scenario():
        history = History(":memory:")
        machine = Machine()
        url = free_url()
        async with MachineServer(machine, url) as server:
            task = asyncio.create_task(watch(history, url))
            await wait_for_state(history, "RUNNING")
            machine.state = State.FAULT
            await server.publish()
            await wait_for_state(history, "FAULT")
        await wait_for_state(history, "OFFLINE")
        task.cancel()
        assert history.report(until=0).faults == 1
        history.close()

    asyncio.run(scenario())
