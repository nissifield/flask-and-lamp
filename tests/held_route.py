"""Synchronize tests that deliberately hold a planner response."""
from contextlib import contextmanager
import time


@contextmanager
def expect_held_route(page, pattern, routes):
    """Wait for both the request event and the matching route callback."""
    assert not routes, "Previous response is still pending"
    with page.expect_request(pattern) as event:
        yield
    # In Firefox the request event can arrive before the Python callback.
    # Pump Playwright events, including when the in-page clock is paused.
    deadline = time.monotonic() + 5
    while not routes and time.monotonic() < deadline:
        page.wait_for_timeout(10)
    assert len(routes) == 1, f"Expected one intercepted request for {pattern}"
    assert routes[0].request == event.value, f"Unexpected request for {pattern}"
