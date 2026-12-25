from machine import Machine, State


def test_broken_cooling_leads_to_a_fault_and_then_a_restart():
    machine = Machine(seed=1)
    machine._cooling_broken = True
    states = []
    for _ in range(60):
        machine.step()
        if not states or states[-1] != machine.state:
            states.append(machine.state)
    assert states[:3] == [State.RUNNING, State.FAULT, State.RUNNING]


def test_no_parts_are_made_during_a_fault():
    machine = Machine(seed=1)
    machine.state = State.FAULT
    machine.temperature = 80
    machine.step()
    assert machine.good_parts + machine.bad_parts == 0
