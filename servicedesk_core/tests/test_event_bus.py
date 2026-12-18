import pytest

from app.core.event_bus import EventBus


@pytest.mark.asyncio
async def test_event_bus_publishes_to_all_subscribers_in_order():
    bus = EventBus()
    received = []

    async def first(event):
        received.append(("first", event))

    def second(event):
        received.append(("second", event))

    bus.subscribe(str, first)
    bus.subscribe(str, second)
    await bus.publish("event")

    assert received == [("first", "event"), ("second", "event")]


@pytest.mark.asyncio
async def test_event_bus_propagates_handler_errors():
    bus = EventBus()

    async def fail(event):
        raise RuntimeError("handler failed")

    bus.subscribe(str, fail)
    with pytest.raises(RuntimeError, match="handler failed"):
        await bus.publish("event")
