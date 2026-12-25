"""A simulated packaging machine that publishes its data over OPC UA."""

import asyncio
import logging
import random
from enum import IntEnum

from asyncua import Server, ua

URL = "opc.tcp://127.0.0.1:4840/machine"
NAMESPACE = "urn:example:packaging-machine"


class State(IntEnum):
    STOPPED = 0
    RUNNING = 1
    FAULT = 2


class Machine:
    """The simulation. One step is one second."""

    MAX_TEMPERATURE = 80.0

    def __init__(self, seed: int | None = None):
        self.random = random.Random(seed)
        self.state = State.RUNNING
        self.temperature = 60.0
        self.good_parts = 0
        self.bad_parts = 0
        self._cooling_broken = False

    def step(self) -> None:
        if self.state == State.RUNNING:
            if self.random.random() < 0.02:
                self._cooling_broken = True
            if self.random.random() < 0.97:
                self.good_parts += 1
            else:
                self.bad_parts += 1

        if self.state == State.RUNNING and self._cooling_broken:
            self.temperature += 3.0
        else:
            target = 60.0 if self.state == State.RUNNING else 40.0
            self.temperature += (target - self.temperature) * 0.2

        if self.temperature > self.MAX_TEMPERATURE:
            self.state = State.FAULT

        # Someone repairs the machine once it has cooled down.
        if self.state == State.FAULT and self.temperature < 45.0:
            self._cooling_broken = False
            self.state = State.RUNNING


class MachineServer:
    """Offers the values of a Machine as OPC UA variables."""

    def __init__(self, machine: Machine, url: str = URL):
        self.machine = machine
        self.url = url

    async def __aenter__(self):
        self.server = Server()
        await self.server.init()
        self.server.set_endpoint(self.url)
        # No encryption and no login. See "Limits" in the README.
        self.server.set_security_policy([ua.SecurityPolicyType.NoSecurity])
        index = await self.server.register_namespace(NAMESPACE)
        folder = await self.server.nodes.objects.add_object(index, "Machine")
        machine = self.machine
        self.variables = {
            "State": await folder.add_variable(index, "State", int(machine.state), ua.VariantType.Int32),
            "Temperature": await folder.add_variable(index, "Temperature", machine.temperature),
            "GoodParts": await folder.add_variable(index, "GoodParts", 0, ua.VariantType.Int64),
            "BadParts": await folder.add_variable(index, "BadParts", 0, ua.VariantType.Int64),
        }
        await self.server.start()
        return self

    async def __aexit__(self, *_):
        await self.server.stop()

    async def publish(self) -> None:
        machine = self.machine
        await self.variables["Temperature"].write_value(round(machine.temperature, 1))
        await self.variables["GoodParts"].write_value(machine.good_parts, ua.VariantType.Int64)
        await self.variables["BadParts"].write_value(machine.bad_parts, ua.VariantType.Int64)
        await self.variables["State"].write_value(int(machine.state), ua.VariantType.Int32)


async def main() -> None:
    logging.getLogger("asyncua").setLevel(logging.ERROR)  # it warns about missing encryption
    machine = Machine()
    async with MachineServer(machine) as server:
        print(f"machine is running at {URL}, stop it with Ctrl+C")
        while True:
            machine.step()
            await server.publish()
            await asyncio.sleep(1)


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        pass
