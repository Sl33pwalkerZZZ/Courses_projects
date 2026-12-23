"""Locked, durable cumulative A1 USD1 allowance. No automatic retries/reset of uncertainty."""
from contextlib import contextmanager
from datetime import datetime, timezone
import json
import hashlib
import os
from pathlib import Path
import tempfile
import time
import uuid
from .locks import try_lock, unlock
from .providers.base import ProviderError
from .providers.deadline import request_deadline
from .feasibility import ProofError

INPUT_NANODOLLARS = 170  # USD0.17/M on-demand input; no cache discount.
OUTPUT_NANODOLLARS = 360  # USD0.36/M, includes reasoning/completion usage.
CONTEXT_TOKENS = 131072
POLICY_VERSION = 2
LIMITS = {'requests': 9, 'tools': 12, 'output': 4000, 'cost': 1000000000}
COUNTERS = {'requests', 'tools', 'input', 'output', 'cost'}
LEGACY_LEDGER_SHA = 'c348816247a550baf16adeecb90b9316f5a1cf08dadabb1b1ec389632288b782'
LEGACY_EVIDENCE_SHA = '2d72ec63aa3abd6889167493e3f5b62f8e88d6bd074ad534c5b3a130062b141a'
LEGACY_ROW_SHA = '39e9821ce1dee7020b698d1439a7ce9d007795441ecdb27aa5cb395ab3ac6953'
LEGACY_BASIS = 'owner-authorized-first403-recovery-2026-12-22'



class LiveBudget:
    def __init__(self, path, *, pricing_verifier=None):
        self.path = Path(path).absolute()
        self.pricing_verifier = pricing_verifier
        self.state = None
        with self._locked():
            pass

    def _validate(self, state):
        try:
            if set(state) != COUNTERS | {'policy_version', 'pending', 'reservations'}:
                raise ValueError()
            if state['policy_version'] != POLICY_VERSION or type(state['pending']) is not bool:
                raise ValueError()
            if any(type(state[k]) is not int or state[k] < 0 for k in COUNTERS):
                raise ValueError()
            if any(state[k] > maximum for k, maximum in LIMITS.items()):
                raise ValueError()
            rows = state['reservations']
            if not isinstance(rows, list) or len(rows) != state['requests']:
                raise ValueError()
            used_input = used_output = used_cost = pending = 0
            for row in rows:
                if (row['input_bound'] != CONTEXT_TOKENS or type(row['output_bound']) is not int
                        or not 1 <= row['output_bound'] <= 600
                        or row['cost_bound_nanodollars'] != CONTEXT_TOKENS * INPUT_NANODOLLARS + row['output_bound'] * OUTPUT_NANODOLLARS
                        or row['status'] not in {'reserved', 'accounted', 'rejected_reserved'}):
                    raise ValueError()
                if row['status'] == 'reserved':
                    pending += 1
                else:
                    i, o = row['input_tokens'], row['output_tokens']
                    if (type(i) is not int or type(o) is not int or not 0 <= i <= CONTEXT_TOKENS
                            or not 0 <= o <= row['output_bound']
                            or row['cost_nanodollars'] != i * INPUT_NANODOLLARS + o * OUTPUT_NANODOLLARS):
                        raise ValueError()
                    if row['status'] == 'rejected_reserved' and (
                            row.get('reconciliation_basis') != LEGACY_BASIS
                            or row.get('original_ledger_sha256') != LEGACY_LEDGER_SHA
                            or row.get('original_row_sha256') != LEGACY_ROW_SHA
                            or row.get('request_number') != 1
                            or row.get('actual_usage_known') is not False
                            or (i,o,row['cost_nanodollars']) != (row['input_bound'],row['output_bound'],row['cost_bound_nanodollars'])
                            or row.get('evidence_sha256') != LEGACY_EVIDENCE_SHA):
                        raise ValueError()
                    used_input += i; used_output += o; used_cost += row['cost_nanodollars']
            if (pending != int(state['pending']) or pending > 1
                    or (used_input, used_output, used_cost) != (state['input'], state['output'], state['cost'])):
                raise ValueError()
            if pending and rows[-1]['status'] != 'reserved':
                raise ValueError()
        except (KeyError, TypeError, ValueError, AttributeError):
            raise ProofError('budget_state_invalid') from None

    @contextmanager
    def _locked(self, *, allow_pending=False):
        # Separate stable inode: replacing the JSON never replaces/unlinks the lock.
        flags = os.O_CREAT | os.O_RDWR | getattr(os, 'O_NOFOLLOW', 0)
        fd = os.open(str(self.path) + '.lock', flags, 0o600)
        acquired = False
        try:
            acquired = try_lock(fd)
            if not acquired:
                raise ProofError('budget_busy')
            if self.path.is_symlink():
                raise ProofError('budget_state_invalid')
            if self.path.exists():
                try:
                    if self.path.stat().st_size > 100000:
                        raise ValueError()
                    # Strict parser rejects duplicate keys / NaN as corruption.
                    from .providers.groq import strict_json
                    self.state = strict_json(self.path.read_bytes())
                    self._validate(self.state)
                except (OSError, ValueError, UnicodeError, RecursionError):
                    raise ProofError('budget_state_invalid') from None
            else:
                if os.fstat(fd).st_size:
                    raise ProofError('budget_ledger_missing')
                self.state = {**dict.fromkeys(COUNTERS, 0), 'policy_version': POLICY_VERSION,
                              'pending': False, 'reservations': []}
                self.save()
            if not os.fstat(fd).st_size:
                os.write(fd, b'A1 budget policy v2\n'); os.fsync(fd)
            if self.state['pending'] and not allow_pending:
                raise ProofError('budget_usage_uncertain')
            yield
        finally:
            if acquired:
                unlock(fd)
            os.close(fd)

    def save(self):
        self._validate(self.state)
        fd, name = tempfile.mkstemp(prefix='.a1-usage-', dir=self.path.parent)
        with os.fdopen(fd, 'w') as f:
            json.dump(self.state, f, indent=2)
            f.write('\n'); f.flush(); os.fsync(f.fileno())
        os.replace(name, self.path)
        if os.name == 'nt':  # Windows cannot fsync a directory; rename durability is left to the filesystem.
            return
        directory = os.open(self.path.parent, os.O_RDONLY)
        try:
            os.fsync(directory)
        finally:
            os.close(directory)

    @staticmethod
    def input_bound(provider, messages, tools, max_output):
        if len(messages) > 12 or not 1 <= len(tools) <= 3:
            raise ProofError('budget_context_unbounded')
        if len(provider.payload(messages, tools, max_output)) > 8000:
            raise ProofError('budget_context_limit')
        return CONTEXT_TOKENS  # Real prompt remains small; reserve full published ceiling.

    def complete(self, provider, messages, tools, *, max_output, wall_deadline=None):
        remaining = 30 if wall_deadline is None else min(30, wall_deadline - time.monotonic())
        if remaining <= 0:
            raise ProofError('proof_timeout')
        with self._locked(), request_deadline(remaining):
            bound = self.input_bound(provider, messages, tools, max_output)
            cost = bound * INPUT_NANODOLLARS + max_output * OUTPUT_NANODOLLARS
            for k, add in [('requests', 1), ('output', max_output), ('cost', cost)]:
                if self.state[k] + add > LIMITS[k]:
                    raise ProofError('budget_' + k)
            # Verify model/context/prices before EACH inference. No auth headers to docs.
            if self.pricing_verifier is None:
                raise ProofError('budget_pricing_unverified')
            verified = self.pricing_verifier()
            if verified != (CONTEXT_TOKENS, INPUT_NANODOLLARS, OUTPUT_NANODOLLARS):
                raise ProofError('budget_pricing_changed')
            self.state['requests'] += 1; self.state['pending'] = True
            reservation = {'input_bound': bound, 'output_bound': max_output,
                           'cost_bound_nanodollars': cost, 'status': 'reserved',
                           'verified_at': datetime.now(timezone.utc).isoformat(),
                           'request_id': str(uuid.uuid4()), 'model': provider.model,
                           'payload_sha256': hashlib.sha256(provider.payload(messages, tools, max_output)).hexdigest()}
            self.state['reservations'].append(reservation)
            self.save()  # Durable before send. Any uncertain failure retains reserved ceiling.
            try:
                completion = provider.complete(messages, tools, max_output=max_output)
            except ProviderError as error:
                if error.http_status is not None:
                    reservation['http_error_receipt'] = {
                        'request_id': reservation['request_id'], 'http_status': error.http_status,
                        'error_code': error.code, 'received_at': datetime.now(timezone.utc).isoformat(),
                    }
                    self.save()  # Directly observed response, but actual usage still unknown/pending.
                raise
            if completion.input_tokens > bound or completion.output_tokens > max_output:
                raise ProofError('budget_usage_inconsistent')
            actual = completion.input_tokens * INPUT_NANODOLLARS + completion.output_tokens * OUTPUT_NANODOLLARS
            self.state['input'] += completion.input_tokens
            self.state['output'] += completion.output_tokens
            self.state['cost'] += actual; self.state['pending'] = False
            reservation.update(status='accounted', input_tokens=completion.input_tokens,
                               output_tokens=completion.output_tokens, cost_nanodollars=actual)
            self.save()
            return completion

    def tool(self):
        with self._locked():
            if self.state['tools'] >= LIMITS['tools']:
                raise ProofError('budget_tools')
            self.state['tools'] += 1; self.save()


    @classmethod
    def recover_owner_acknowledged_first_403(cls, records_directory):
        """One-time recovery authorized by owner2026-12-22, NOT a provider attestation.

        Exact historical bytes pinned; no arbitrary evidence path/request selection.
        Preserves full ceiling debit. Every other uncertain request stays blocked.
        """
        records = Path(records_directory).absolute()
        if any(not (records / name).is_file() or (records / name).is_symlink()
               for name in ('A1_LIVE_USAGE.json', 'A1_LIVE_catalog.json')):
            raise ProofError('budget_legacy_recovery_mismatch')
        instance = object.__new__(cls)
        instance.path = records / 'A1_LIVE_USAGE.json'
        instance.pricing_verifier = None; instance.state = None
        with instance._locked(allow_pending=True):
            ledger_bytes = instance.path.read_bytes()
            evidence_bytes = (records / 'A1_LIVE_catalog.json').read_bytes()
            if (hashlib.sha256(ledger_bytes).hexdigest() != LEGACY_LEDGER_SHA
                    or hashlib.sha256(evidence_bytes).hexdigest() != LEGACY_EVIDENCE_SHA
                    or instance.state['requests'] != 1 or not instance.state['pending']
                    or instance.state['tools'] != 0):
                raise ProofError('budget_legacy_recovery_mismatch')
            row = instance.state['reservations'][0]
            if hashlib.sha256(json.dumps(row,sort_keys=True,separators=(',',':')).encode()).hexdigest() != LEGACY_ROW_SHA:
                raise ProofError('budget_legacy_recovery_mismatch')
            instance.state['input'] += row['input_bound']
            instance.state['output'] += row['output_bound']
            instance.state['cost'] += row['cost_bound_nanodollars']
            instance.state['pending'] = False
            row.update(status='rejected_reserved', reconciliation_basis=LEGACY_BASIS,
                       request_number=1, original_ledger_sha256=LEGACY_LEDGER_SHA,
                       original_row_sha256=LEGACY_ROW_SHA, actual_usage_known=False,
                       evidence_sha256=LEGACY_EVIDENCE_SHA, input_tokens=row['input_bound'],
                       output_tokens=row['output_bound'], cost_nanodollars=row['cost_bound_nanodollars'],
                       reconciled_at=datetime.now(timezone.utc).isoformat())
            instance.save()
        return instance.state
