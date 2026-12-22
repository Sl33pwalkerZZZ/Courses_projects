"""Pinned owner-authorized recovery; never arbitrary provider attestation."""
import hashlib
import json
from pathlib import Path
import shutil
import tempfile
import unittest
from unittest.mock import Mock
from urllib.error import HTTPError

from agent_core.feasibility import ProofError, TOOLS
from agent_core.live_budget import LiveBudget
from agent_core.providers.base import ProviderError
from agent_core.providers.groq import GroqProvider


class LegacyRecoveryTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.path = self.root/'A1_LIVE_USAGE.json'
        self.evidence = self.root/'A1_LIVE_catalog.json'
        fixtures = Path(__file__).parent/'fixtures'
        shutil.copyfile(fixtures/'legacy_usage.json', self.path)
        shutil.copyfile(fixtures/'legacy_denial.json', self.evidence)

    def test_altered_evidence_or_reservation_is_rejected_without_mutation(self):
        for target in (self.path, self.evidence):
            original = target.read_bytes()
            target.write_bytes(original+b' ')
            before = self.path.read_bytes()
            with self.assertRaisesRegex(ProofError, 'budget_legacy_recovery_mismatch'):
                LiveBudget.recover_owner_acknowledged_first_403(self.root)
            self.assertEqual(self.path.read_bytes(), before)
            target.write_bytes(original)

    def test_recovery_respects_existing_lock(self):
        instance = object.__new__(LiveBudget)
        instance.path = self.path
        with instance._locked(allow_pending=True):
            with self.assertRaisesRegex(ProofError, 'budget_busy'):
                LiveBudget.recover_owner_acknowledged_first_403(self.root)

    def test_new_http_rejection_receipt_is_bound_and_still_pending(self):
        path = self.root/'new.json'
        transport = Mock(side_effect=HTTPError('https://example.test',403,'',{},None))
        provider = GroqProvider(api_key='synthetic-key',transport=transport)
        with self.assertRaises(ProviderError):
            LiveBudget(path,pricing_verifier=lambda:(131072,170,360)).complete(
                provider,[],TOOLS,max_output=600)
        state = json.loads(path.read_text())
        row = state['reservations'][0]
        self.assertTrue(state['pending'])
        self.assertEqual(row['http_error_receipt']['request_id'], row['request_id'])
        self.assertEqual(row['http_error_receipt']['http_status'],403)
        self.assertEqual(row['model'],provider.model)
        self.assertEqual(row['payload_sha256'],hashlib.sha256(provider.payload([],TOOLS,600)).hexdigest())
        with self.assertRaisesRegex(ProofError,'budget_usage_uncertain'):
            LiveBudget(path)
        self.assertEqual(transport.call_count,1)
