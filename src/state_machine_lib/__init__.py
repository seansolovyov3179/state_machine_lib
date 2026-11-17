"""Public surface for state_machine_lib.

Only ``StateMachine``, ``TransitionError`` and ``UnknownStateError`` are
exported.  Keeping the surface small means callers cannot accidentally
depend on internal helpers.
"""

from .core import StateMachine, TransitionError, UnknownStateError

__all__ = ["StateMachine", "TransitionError", "UnknownStateError"]
