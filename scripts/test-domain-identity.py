#!/usr/bin/env python3
"""T0 executable examples of the proposed contract, not a PostgreSQL proof."""
import copy
import json
from pathlib import Path
import unittest

CONTRACT = Path(__file__).resolve().parents[1] / "database/ddl/domain-identity.json"
DATA = json.loads(CONTRACT.read_text(encoding="utf-8"))


def command(state, case):
    """Small reference model: changes only after all preconditions pass."""
    op = case["op"]
    if op == "resolve":
        return "ok" if case["known"] else "not_found"
    if op == "create":
        if not case["prefix_active"]:
            return "inactive_prefix"
        if case["uuid_version"] != 7:
            return "invalid_reference"
    if not case.get("actor"):
        return "identity_required"
    if "claimed_actor" in case:
        return "actor_override"
    if op == "create":
        state.update(creator=case["actor"], last_actor=case["actor"], version=1,
                     deleted=False, active=True, deleted_at=None, deleted_by=None)
        return "ok"
    if not case.get("in_scope", True):
        return "not_found"
    if case["expected_version"] != state["version"]:
        return "version_conflict"
    if op == "restore" and case.get("activate", False):
        return "invalid_transition"
    if op == "restore" and not case.get("key_available", True):
        return "restore_conflict"
    if op == "delete":
        state['audit_before'] = copy.deepcopy(state)
        if state['active']:
            state['deactivated_at'] = 'transaction_time'
        state.update(deleted=True, active=False, deleted_at="transaction_time", deleted_by=case["actor"])
    elif op == "restore":
        state.update(deleted=False, active=False, deleted_at=None, deleted_by=None)
    elif op != "edit":
        raise ValueError(op)
    state.update(last_actor=case["actor"], version=state["version"] + 1)
    return "ok"


class ContractExamples(unittest.TestCase):
    def test_vectors(self):
        self.assertEqual(len({c['id'] for c in DATA['cases']}), len(DATA['cases']))
        for case in DATA['cases']:
            with self.subTest(case=case['id']):
                state = dict(id="original", creator="A", last_actor="A", version=1,
                             deleted=case.get('deleted', False),
                             active=case.get('active', not case.get('deleted', False)),
                             deactivated_at=case.get('deactivated_at'),
                             deleted_at="old" if case.get('deleted') else None,
                             deleted_by="A" if case.get('deleted') else None)
                before = copy.deepcopy(state)
                result = command(state, case)
                self.assertEqual(result, case['expect'])
                if result != 'ok' or case['op'] == 'resolve':
                    self.assertEqual(state, before)
                elif case['op'] in ('edit', 'delete', 'restore'):
                    self.assertEqual(state['creator'], 'A')
                    self.assertEqual(state['id'], 'original')
                    self.assertEqual(state['last_actor'], 'B')
                    self.assertEqual(state['version'], 2)
                    if case['op'] == 'delete':
                        self.assertEqual((state['deleted'], state['active'], state['deleted_at'], state['deleted_by']),
                                         (True, False, 'transaction_time', 'B'))
                        expected_end = 'transaction_time' if before['active'] else before['deactivated_at']
                        self.assertEqual(state['deactivated_at'], expected_end)
                        self.assertEqual(state['audit_before'], before)
                    if case['op'] == 'restore':
                        self.assertEqual((state['deleted'], state['active'], state['deleted_at'], state['deleted_by']),
                                         (False, False, None, None))
                        self.assertEqual(state['deactivated_at'], before['deactivated_at'])

    def test_competing_writes(self):
        state = dict(creator='A', last_actor='A', version=1, deleted=False, active=True)
        self.assertEqual(command(state, dict(op='edit', actor='B', expected_version=1)), 'ok')
        after_winner = copy.deepcopy(state)
        self.assertEqual(command(state, dict(op='delete', actor='C', expected_version=1)), 'version_conflict')
        self.assertEqual(state, after_winner)


if __name__ == '__main__':
    unittest.main()
