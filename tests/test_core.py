import unittest

from state_machine_lib import StateMachine, TransitionError, UnknownStateError


class ConstructionTests(unittest.TestCase):
    def test_initial_state_is_current(self):
        sm = StateMachine(["idle", "running"], "idle")
        self.assertEqual(sm.current, "idle")
        self.assertEqual(sm.initial, "idle")

    def test_states_are_kept_in_order(self):
        sm = StateMachine(["a", "b", "c"], "a")
        self.assertEqual(sm.states, ("a", "b", "c"))

    def test_empty_state_list_is_rejected(self):
        with self.assertRaises(ValueError):
            StateMachine([], "a")

    def test_duplicate_states_are_rejected(self):
        with self.assertRaises(ValueError):
            StateMachine(["a", "a"], "a")

    def test_initial_must_be_known(self):
        with self.assertRaises(ValueError):
            StateMachine(["a", "b"], "c")

    def test_is_state(self):
        sm = StateMachine(["a", "b"], "a")
        self.assertTrue(sm.is_state("a"))
        self.assertFalse(sm.is_state("z"))


class TransitionTests(unittest.TestCase):
    def setUp(self):
        self.sm = StateMachine(["idle", "running", "done"], "idle")
        self.sm.add_transition("idle", "start", "running")
        self.sm.add_transition("running", "finish", "done")

    def test_fire_returns_new_state(self):
        self.assertEqual(self.sm.fire("start"), "running")
        self.assertEqual(self.sm.current, "running")

    def test_fire_unknown_event_raises_and_leaves_state(self):
        with self.assertRaises(TransitionError) as ctx:
            self.sm.fire("finish")
        self.assertEqual(ctx.exception.state, "idle")
        self.assertEqual(ctx.exception.event, "finish")
        self.assertEqual(self.sm.current, "idle")

    def test_event_illegal_from_other_state_raises(self):
        self.sm.fire("start")
        with self.assertRaises(TransitionError):
            self.sm.fire("start")
        self.assertEqual(self.sm.current, "running")

    def test_can_reflects_current_state(self):
        self.assertTrue(self.sm.can("start"))
        self.assertFalse(self.sm.can("finish"))
        self.sm.fire("start")
        self.assertFalse(self.sm.can("start"))
        self.assertTrue(self.sm.can("finish"))

    def test_events_lists_allowed_events_in_registration_order(self):
        sm = StateMachine(["a", "b", "c", "d"], "a")
        sm.add_transition("a", "second", "b")
        sm.add_transition("a", "first", "c")
        sm.add_transition("b", "other", "d")
        self.assertEqual(sm.events(), ("second", "first"))

    def test_same_event_from_different_states(self):
        sm = StateMachine(["a", "b", "c"], "a")
        sm.add_transition("a", "go", "b")
        sm.add_transition("b", "go", "c")
        self.assertEqual(sm.fire("go"), "b")
        self.assertEqual(sm.fire("go"), "c")

    def test_overwrite_transition_target(self):
        sm = StateMachine(["a", "b", "c"], "a")
        sm.add_transition("a", "go", "b")
        sm.add_transition("a", "go", "c")
        self.assertEqual(sm.fire("go"), "c")

    def test_add_transitions_bulk(self):
        sm = StateMachine(["a", "b", "c"], "a")
        sm.add_transitions([("a", "go", "b"), ("b", "go", "c")])
        self.assertEqual(sm.fire("go"), "b")
        self.assertEqual(sm.fire("go"), "c")

    def test_add_transition_rejects_unknown_from_state(self):
        with self.assertRaises(UnknownStateError) as ctx:
            self.sm.add_transition("ghost", "go", "running")
        self.assertEqual(ctx.exception.state, "ghost")

    def test_add_transition_rejects_unknown_to_state(self):
        with self.assertRaises(UnknownStateError) as ctx:
            self.sm.add_transition("idle", "go", "ghost")
        self.assertEqual(ctx.exception.state, "ghost")

    def test_reset_returns_to_initial(self):
        self.sm.fire("start")
        self.assertEqual(self.sm.reset(), "idle")
        self.assertEqual(self.sm.current, "idle")

    def test_reset_on_fresh_machine_is_idempotent(self):
        self.assertEqual(self.sm.reset(), "idle")
        self.assertEqual(self.sm.reset(), "idle")


if __name__ == "__main__":
    unittest.main()
