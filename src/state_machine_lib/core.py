"""A finite state machine that refuses transitions it was not told about.

The design goal is strictness: an event that is not explicitly allowed from
the current state raises ``TransitionError`` rather than being silently
ignored.  That makes bugs visible at the call site instead of leaving the
machine in a state the caller did not expect.
"""

from __future__ import annotations

from typing import Dict, Iterable, List, Optional, Tuple


class TransitionError(Exception):
    """Raised when an event is not permitted from the current state."""

    def __init__(self, state: str, event: str) -> None:
        self.state = state
        self.event = event
        super().__init__(
            "event {!r} is not allowed from state {!r}".format(event, state)
        )


class UnknownStateError(Exception):
    """Raised when a state name that was never registered is used."""

    def __init__(self, state: str) -> None:
        self.state = state
        super().__init__("unknown state {!r}".format(state))


class StateMachine:
    """A deterministic finite state machine with explicit transitions.

    Transitions are registered as ``(from_state, event) -> to_state``.  The
    same event may be registered from different states and may lead to
    different targets; there is no implicit fall-through and no wildcard.

    ``initial`` must be one of the states named in ``states``.  States that
    appear only as transition targets are still valid targets but must be
    listed in ``states`` so that ``is_state`` and ``reset`` can reason about
    them without guessing.
    """

    def __init__(self, states: Iterable[str], initial: str) -> None:
        states = list(states)
        if not states:
            raise ValueError("at least one state is required")
        if len(set(states)) != len(states):
            raise ValueError("states must be unique")
        if initial not in states:
            raise ValueError(
                "initial state {!r} is not in states".format(initial)
            )
        self._states: Tuple[str, ...] = tuple(states)
        self._initial: str = initial
        self._current: str = initial
        # Keyed by (from_state, event).  A plain dict is enough because the
        # number of transitions in a hand-written machine is tiny.
        self._transitions: Dict[Tuple[str, str], str] = {}

    # -- introspection -------------------------------------------------

    @property
    def states(self) -> Tuple[str, ...]:
        """The registered state names, in registration order."""
        return self._states

    @property
    def initial(self) -> str:
        """The state the machine starts in."""
        return self._initial

    @property
    def current(self) -> str:
        """The state the machine is in right now."""
        return self._current

    def is_state(self, state: str) -> bool:
        """Return ``True`` if *state* was registered."""
        return state in self._states

    def can(self, event: str) -> bool:
        """Return ``True`` if *event* is allowed from the current state."""
        return (self._current, event) in self._transitions

    def events(self) -> Tuple[str, ...]:
        """Events allowed from the current state, in registration order.

        The order is the order in which the transitions were added, which is
        stable and therefore safe to assert on in tests.
        """
        return tuple(
            event
            for (state, event) in self._transitions
            if state == self._current
        )

    # -- registration --------------------------------------------------

    def add_transition(self, from_state: str, event: str, to_state: str) -> None:
        """Register that *event* moves *from_state* to *to_state*.

        Both states must already be registered.  Re-registering the same
        ``(from_state, event)`` pair overwrites the previous target; that is
        deliberate so a machine can be built up incrementally, but it is the
        caller's responsibility not to rely on the old target afterwards.
        """
        if from_state not in self._states:
            raise UnknownStateError(from_state)
        if to_state not in self._states:
            raise UnknownStateError(to_state)
        self._transitions[(from_state, event)] = to_state

    def add_transitions(
        self, transitions: Iterable[Tuple[str, str, str]]
    ) -> None:
        """Register several ``(from_state, event, to_state)`` triples.

        Validation happens per triple; if a later triple is invalid the
        earlier ones remain registered.  That mirrors ``add_transition``
        being called in a loop and keeps the failure mode obvious.
        """
        for from_state, event, to_state in transitions:
            self.add_transition(from_state, event, to_state)

    # -- driving -------------------------------------------------------

    def fire(self, event: str) -> str:
        """Apply *event* and return the new state.

        Raises ``TransitionError`` if the event is not allowed from the
        current state.  The current state is left untouched on failure.
        """
        key = (self._current, event)
        if key not in self._transitions:
            raise TransitionError(self._current, event)
        self._current = self._transitions[key]
        return self._current

    def reset(self) -> str:
        """Return to the initial state and return it."""
        self._current = self._initial
        return self._current

    def __repr__(self) -> str:  # pragma: no cover - trivial
        return "StateMachine(current={!r}, states={!r})".format(
            self._current, self._states
        )
