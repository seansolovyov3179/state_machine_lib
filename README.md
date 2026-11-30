# state_machine_lib

A finite state machine that rejects impossible transitions instead of ignoring them.

```python
from state_machine_lib import StateMachine, TransitionError

sm = StateMachine(["idle", "running", "done"], "idle")
sm.add_transition("idle", "start", "running")
sm.add_transition("running", "finish", "done")

assert sm.current == "idle"
assert sm.fire("start") == "running"
assert sm.can("finish") is True

sm.reset()
try:
    sm.fire("finish")
except TransitionError as exc:
    assert exc.state == "idle"
    assert exc.event == "finish"
```

## Why this exists

Most small state-machine helpers let you fire any event and either ignore events
that have no transition or fall back to a default.  That hides typos in event
names and lets a machine drift into a state the caller did not intend.  This
library takes the opposite position: an event that was not explicitly registered
from the current state raises `TransitionError`, and the current state is left
unchanged.  The trade-off is that every legal transition must be written down;
there is no wildcard and no implicit self-loop.  In exchange, an unexpected event
becomes a loud failure at the call site rather than a silent no-op.

## API

The package exports exactly three names.

- `StateMachine(states, initial)` — `states` is an iterable of unique state
  names, `initial` must be one of them.  Raises `ValueError` for an empty list,
  duplicate names, or an unknown initial state.
- `StateMachine.add_transition(from_state, event, to_state)` — registers a
  transition.  Both states must already be registered, otherwise
  `UnknownStateError` is raised.  Re-registering the same `(from_state, event)`
  pair overwrites the previous target.
- `StateMachine.add_transitions(iterable_of_triples)` — convenience wrapper
  around `add_transition`.
- `StateMachine.fire(event)` — applies the event and returns the new state, or
  raises `TransitionError`.
- `StateMachine.reset()` — returns to the initial state and returns it.
- `StateMachine.can(event)` — `True` if the event is allowed from the current
  state.
- `StateMachine.events()` — tuple of events allowed from the current state, in
  registration order.
- `StateMachine.is_state(name)` — `True` if the name was registered.
- Properties `states`, `initial`, `current`.
- `TransitionError` — has `.state` and `.event` attributes.
- `UnknownStateError` — has a `.state` attribute.

## The awkward edge

`add_transitions` validates each triple as it goes.  If the third triple is
invalid, the first two are already registered.  There is no rollback.  This is
intentional: it matches calling `add_transition` in a loop, and it means a
partially-built machine is still usable rather than being silently discarded.
If you need all-or-nothing registration, validate the triples yourself before
calling `add_transitions`.

## Design notes

The window stores values eagerly rather than keeping running aggregates. Running
sums drift with floating point over long streams, and recomputing from a small
buffer is cheap enough that the drift is not worth the speed.

## Performance

The window keeps a bounded buffer, so `push` is constant time and memory does not
grow with the length of the stream. `peak` and `trough` are linear in the window
size, which is the trade that keeps `push` cheap.

