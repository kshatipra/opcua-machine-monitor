import pytest

from history import History


@pytest.fixture
def history():
    history = History(":memory:")
    yield history
    history.close()


def test_adds_up_the_time_in_each_state(history):
    for time, state in [(0, "RUNNING"), (60, "FAULT"), (90, "RUNNING"), (100, "STOPPED")]:
        history.add(time, state)
    report = history.report(until=130)
    assert (report.running, report.fault, report.stopped) == (70, 30, 30)
    assert report.faults == 1
    assert report.availability == pytest.approx(70 / 130)


def test_offline_time_does_not_count(history):
    history.add(0, "RUNNING")
    history.add(10, "OFFLINE")
    report = history.report(until=1000)
    assert report.offline == 990
    assert report.availability == 1.0


def test_empty_history_has_no_availability(history):
    assert history.report(until=10).availability is None
