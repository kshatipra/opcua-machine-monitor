# OPC UA machine monitor

OPC UA is the standard many factory machines use to share their data. Here a simulated packaging machine publishes its state, temperature and part counts. A monitor connects to it, saves every state change and works out how long the machine was down.

## Run it

Needs Python 3.12 or newer.

```
pip install -r requirements.txt
python machine.py              # terminal 1
python monitor.py              # terminal 2, stop with Ctrl+C
python monitor.py --report
```

The machine's cooling breaks now and then. It gets too hot, stops with a fault, cools down and starts again. A run looks like this:

```
20:50:36  RUNNING
20:50:42  FAULT
20:50:52  RUNNING
20:51:04  FAULT
connection lost or not possible: ConnectionError
```

and the report for it:

```
running         18 s
stopped          0 s
fault           17 s  (2 times)
offline          5 s  (not counted)
availability 50.7%
```

Availability is the running time divided by the total time. When the monitor has no connection it can't know what the machine is doing, so that time is listed separately and not counted.

## The code

- `machine.py`: the simulation, and the OPC UA server around it
- `monitor.py`: the client. It subscribes to the state, so the server reports changes and the monitor doesn't have to keep asking.
- `history.py`: saves the changes in SQLite and does the calculation

Run the tests with `pytest`. One of them starts a real server, causes a fault, switches the server off and checks that all of it was recorded.

You can also look at the machine with a free OPC UA browser such as UaExpert. The address is `opc.tcp://127.0.0.1:4840/machine`.

## Limits

There is no encryption and no login, so the server only listens on your own computer. A real installation would use certificates. The monitor watches one machine and saves only its state, not the temperature or the part counts.
