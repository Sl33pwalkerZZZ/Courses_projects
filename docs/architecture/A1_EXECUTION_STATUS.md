# A1 — execution ledger

> Публикуемый checkpoint: raw диагностические JSON, live budget ledger/lock и browser evidence ниже — локальные исторические артефакты, намеренно не включены в Git. Их упоминание не означает доступность из clone. Агрегаты сохранены здесь; свежая проверка и воспроизводимый MOCK: [A1_CHECKPOINT_RELEASE](A1_CHECKPOINT_RELEASE.md).

## FINAL — 2026-12-22: A1.1–A1.6 PASS (isolated pilot)

Не production rollout и не A2. Три checkpoint commits сохранены:
6cff50d / f6bc56d /01579c0; HEAD01579c0, index empty, no further commits/push/switch.
Рабочая SQLite/settings SHA неизменны; integrity ok/FK0;Course8published,
Course10unpublished, его policy enabled/issuer_approved false.97 исходных status paths
сохранились. No media/course/learner writes; прежний full-media temporary baseline
недоступен, новый115media hash audit НЕ заявляется. Все QA-процессы остановлены.

| Stage | Verdict | Actual evidence |
|---|---|---|
| A1.0-C | PASS(previous) | exactly3checkpoint commits; not repeated |
| A1.1 | PASS | catalog dependent loop + different goal tool, actual Groq |
| A1.2 | PASS |3closed read tools/2profiles/ACL/bounded loop/prompt injection tests |
| A1.3 | PASS |3models/0001 additive/owner API/idempotency/caps/cache/legacy upgrade |
| A1.4 | PASS | actual separate worker, SQLite CAS/flock/expiry/cancel/contention/shutdown |
| A1.5 | PASS | actual event UI, safe polling/history/cancel/RU-KK-EN |
| A1.6 | PASS | real UI queue → actual live worker → tab recovery + regression |

Live:9/9attempts,5/12tools, first403 UNKNOWN actual usage/fullUSD0.02249824 retained.
8successful calls:2797input/321output, computedUSD0.00059105.
Conservative totalUSD0.02308929/input133869/output921;pendingfalse.
Remaining moneyUSD0.97691071/tools7/output3079 BUT requests0: **NO MORE LIVE**.
Old denial evidence unchanged. No general arbitrary-JSON settlement, exact pinned
owner-authorized recovery only; hashes never labelled independent provider proof.
Same-client/models200 then8successfulPOST verifies working identifying client; exact
firstPOST cause still unknown, no permission-policy bypass or model/account switch.

Final fresh verification:
- recovery36offlinePASS; final AgentCore64PASS (36offline+28runtime);
- broader backend291run/290PASS/1SKIP/0FAIL before last4 test additions; those4
  independently PASS in final64 run (not a repeated broader-suite run);
- frontend focused78PASS, full666PASS after all UI fixes; lint0errors/warnings;
- production buildPASS2.33s, main516.64kB warning retained; lazy Activity5.84kB;
- isolated check0issues/makemigrations --check no changes;
- real Firefox143/BiDi60layout cases zerooverflow/rawkeys, actual keyboard,
  root200%/320px/reduced-motion, UI pending/error/retry/idempotency/cancel/account isolation;
- targeted A1secret/largefile/whitespace scans PASS; git diff/cached --check PASS.
Independent native security_reviewer/frontend_reviewer actually ran read-only;
confirmed in-scope issues fixed. No native browser reviewer run; browser evidence main-agent.

Runtime entrypoint `agent_core.qa_settings` requires explicit external root, synthetic
fixture only, liveOFF. Original settings/production deployment unchanged.
[Implementation](A1_AGENT_CORE_IMPLEMENTATION.md), [QA+exact commands](A1_INTEGRATED_QA.md),
[Operations](A1_WORKER_OPERATIONS.md), [Provider/budget](A1_PROVIDER_FEASIBILITY.md).

### Limitations / next action

Owner review A1 uncommitted pilot. No A2 implementation. Before production: explicit
external-data/retention/budget/config/migration approvals; PostgreSQL and concurrency
rehearsal before multiple workers.64tests include actual SQLite contention and separate
process lock, not production throughput. Provider deadline POSIX/main-thread only.
Chromium/physical mobile/screen reader/native zoom not newly verified. MCP missing
Firefox1588; existing1553 current-driver DOM checks timed out; installed143BiDi used.
Impeccable context only; sidecar sync/doctor not run. F1 interrupted/SMTP unresolved,
F2–F7/publication/certificates remain separate. Existing local materials not cleaned.

### Actual A1 file inventory

Includes prior interrupted A1 work plus this continuation, source/docs/sanitized evidence;
not a staging authorization. Runtime `A1_LIVE_USAGE.json.lock` retained locally and
excluded from the source list. Working settings is pre-existing and excluded.

68paths; final Git 12modified tracked/103grouped untracked.

```text
agent_core/__init__.py
agent_core/apps.py
agent_core/feasibility.py
agent_core/live_budget.py
agent_core/live_proof.py
agent_core/management/__init__.py
agent_core/management/commands/__init__.py
agent_core/management/commands/agent_worker.py
agent_core/migrations/0001_initial.py
agent_core/migrations/__init__.py
agent_core/models.py
agent_core/providers/__init__.py
agent_core/providers/base.py
agent_core/providers/deadline.py
agent_core/providers/groq.py
agent_core/providers/pricing.py
agent_core/qa_settings.py
agent_core/registry.py
agent_core/runner.py
agent_core/state.py
agent_core/tests/__init__.py
agent_core/tests/fixtures/legacy_denial.json
agent_core/tests/fixtures/legacy_usage.json
agent_core/tests/test_deadline.py
agent_core/tests/test_legacy_recovery.py
agent_core/tests/test_provider.py
agent_core/tests/test_runtime.py
agent_core/urls.py
agent_core/views.py
agent_core/worker.py
config/agent_runtime.py
docs/architecture/A1_1_FEASIBILITY_PLAN.md
docs/architecture/A1_AGENT_CORE_IMPLEMENTATION.md
docs/architecture/A1_EXECUTION_STATUS.md
docs/architecture/A1_INTEGRATED_QA.md
docs/architecture/A1_LIVE_USAGE.json
docs/architecture/A1_LIVE_WORKER.json
docs/architecture/A1_LIVE_catalog.json
docs/architecture/A1_LIVE_catalog_2.json
docs/architecture/A1_LIVE_goal.json
docs/architecture/A1_PROVIDER_DIAGNOSTIC.json
docs/architecture/A1_PROVIDER_DIAGNOSTIC_RECOVERY.json
docs/architecture/A1_PROVIDER_FEASIBILITY.md
docs/architecture/A1_WORKER_OPERATIONS.md
docs/architecture/evidence/a1/browser-interactions.json
docs/architecture/evidence/a1/browser-matrix.json
docs/architecture/evidence/a1/browser-partial-failure.json
docs/architecture/evidence/a1/browser-reduced-motion.json
docs/architecture/evidence/a1/final-agent-1440-dark.png
docs/architecture/evidence/a1/final-agent-1440-light.png
docs/architecture/evidence/a1/final-agent-390-dark.png
docs/architecture/evidence/a1/final-agent-390-light.png
docs/architecture/evidence/a1/idle-worker.json
docs/architecture/evidence/a1/migration-evidence.json
docs/project-memory/AI_INTEGRATIONS.md
docs/project-memory/ARCHITECTURE.md
docs/project-memory/CURRENT_STATE.md
docs/project-memory/DECISIONS.md
docs/project-memory/ROADMAP.md
frontend/src/App.jsx
frontend/src/i18n/locales/en.json
frontend/src/i18n/locales/kk.json
frontend/src/i18n/locales/ru.json
frontend/src/pages/AgentActivity.css
frontend/src/pages/AgentActivity.jsx
frontend/src/pages/Profile.jsx
frontend/src/utils/agentActivity.js
frontend/tests/agent-activity.test.mjs
```

## Historical progress below (superseded by FINAL above)

## Integrated QA started — 2026-12-22

A1.2–A1.4 focused runtime18PASS, broader Django237run/1skip/0fail; frontend666PASS, lint/buildPASS. Fresh legacy-schema upgrade to agent0001 preserves synthetic LMS records, integrity ok/FK0. Native security/frontend reviews performed; reported frontend timeline/history loading issues fixed. Base settings untouched; opt-in overlay now REQUIRES existing external isolated root and cannot inherit working DB. Real Firefox143/BiDi UI login/create/queued PASS; tab closed before worker. Next: single actual persistent worker run under remaining3requests; ledger6requests/3tools/output796/USD0.02287429 incl full unknown first reserve.

## Recovery — 2026-12-22 (current; supersedes historical status below)

HEAD01579c0 / design/d6-learning-profile / index empty; checkpoint commits preserved.
Recovered first inference: HTTP403, requests1/tools0, actual tokens/cost UNKNOWN,
full reserved USD0.02249824. Original catalog evidence has no HTTP-status field or UUID:
never retroactively enriched. GET/models previous default Python client403(edge1010),
identifying client200. Fresh same Groq adapter opener + AI-Courses-A1/1.0 GET/models200,
approved model listed (A1_PROVIDER_DIAGNOSTIC_RECOVERY.json). This supports a client
configuration issue; exact original POST denial/account restrictions NOT proven resolved.
Official model page rechecked: input0.17/output0.36 USD/M, context131072.

Fresh offline36PASS: python -B -m unittest discover -s agent_core/tests -v;
includes actual localhost slow-drip deadline + process lock. Exact test backup verified
at /tmp/a1-test-preserve-7cdby0dk/test_provider.py before narrow edit. Auto-review rejected
an earlier broad truncating edit/test command; it did not execute. Safe exact patch and
separate offline run succeeded. Native security_reviewer follow-up: no blocking issue
in pinned recovery; future receipts remain pending, metadata schema hardening deferred.

Generic arbitrary-JSON reconciliation removed. One-time owner-authorized migration is
pinned to entire original ledger, row and evidence, under lock, full ceiling debit;
this is administrative authorization, NOT independent provider attestation. Replay denied.
Recovery executed once; original catalog evidence unchanged. Catalog attempt2 completed: search → read returned lesson ID → final grounded answer (3 model calls,2 tools). Goal completed: goal context → grounded prerequisite (2 model calls,1 tool). A1.1 PASS. No greeting call to preserve integrated budget.
Current cumulative6/9requests,3/12tools; details in A1_LIVE_USAGE.json. A1.2 registry+runner and A1.3/4 isolated schema/API/worker prototype implemented; focused runtime17PASS. Broader gates/review/QA pending.
Historical pre-call plan: execute this specific recovery, then catalog attempt2 only.
Budget after recovery: requests1/9, tools0/12, output ceiling charged600/4000,
USD0.02249824 retained; remaining USD0.97750176. No automatic retry. Another403 stops live.
A1.1 INCOMPLETE; A1.2–A1.6 NOT STARTED until actual live gate acceptance.


Дата начала: 2026-12-21. Branch `design/d6-learning-profile`.
Starting HEAD `5eaa04bafcbb2bf6aa32b84eb3310f9a0838a65b`.
Owner authorization UPDATED: A1 FULL resume / budget revision, cumulative USD1.00,
9 requests /12 tools /4000 output tokens, no input-token quota, no automatic retries.
Reserve documented full model context at current on-demand rates before EVERY send.
No additional commits. Previous USD0.05/12000-input stop remains historical below.

## Approved checkpoint — PASS

| Group | Files | Commit |
|---|---:|---|
| A F0 source/tests | 21 | `6cff50d484a50b3c901851920dad01fab233cca0` |
| B F0 report | 1 | `f6bc56d0a742dbc945fceaf3383a8916781cfc61` |
| C architecture/memory | 12 | `01579c0d0c7562886775df820ae5b4a4d6e9956c` |

34 unique exact reviewed blobs; parent chain/count verified; D/E excluded. Index empty.
Native security_reviewer reviewed all34: no checkpoint blocker; targeted scan passed.
Working DB/settings hashes match A1.0; integrity ok/FK0, Course8 published,
Course10 unpublished, its policy/issuer approval disabled. Other user/release refs intact.
Temporary checkpoint source snapshot: `/tmp/ai-a1-checkpoint-kqql19bj/` (not durable backup).
Baseline inventory: `/tmp/ai-a10-baseline-_8q9p_3p/` (11843 entries; includes media).

## Resume in progress — 2026-12-21

Git/HEAD/index and protected11843 entries verified against prior stop. Existing A1 work preserved.
Implementing revised monetary reservation, enforced POSIX ledger lock and total HTTP deadline.
Offline31PASS (real loopback slow-drip, real subprocess lock); revised pre-live security review no blockers. Official pricing verified by public HTTP page:131072/170/360. Next: first synthetic catalog proof; reserveUSD0.02249824 before send, no retries. No new live call at this revision. A1.2+ not started.

## Previous stop status (historical; resume above supersedes)

| Stage | Status | Evidence |
|---|---|---|
| A1.0-C | PASS | 3 commits /34exact blobs/empty index/protected state verified |
| A1.1 | BLOCKED | Adapter +25offline tests pass; mandatory live proof not executed |
| A1.2 | NOT STARTED | Registry/profiles/LMS tools not implemented |
| A1.3 | NOT STARTED | No models/migrations/API/events persistence |
| A1.4 | NOT STARTED | No DB worker/leases/recovery |
| A1.5 | NOT STARTED | No Activity UI/polling/routes/frontend changes |
| A1.6 | NOT STARTED | No worker-to-provider/browser integrated acceptance |

A1 is NOT complete. A2 not started. Stop required by owner rule: do not send if a
reliable conservative upper bound cannot be established. No additional approval is
needed for the already authorized USD0.05; the missing item is a technically justified
pre-dispatch bound within12000 input, plus hard total deadline/enforced proof ledger lock.

## Live usage — cumulative entire A1

Requests0 / tools0 / input0 / output0 / estimated spend **USD0**; no reservations sent.
No API key/account values read for live dispatch; model/account access not validated.
Official docs checked2026-12-21:20b on-demand USD0.17/M input,0.36/M output;
no cached discount assumed. Sources: [provider report](A1_PROVIDER_FEASIBILITY.md).
No quota purchase, activation, model switch or provider retry.

## Decisions / blocker

- Existing stateless AI Guide remains byte-exact; no SDK/dependencies installed.
- Earlier payload bytes+2048 token heuristic removed after independent native
  security_reviewer rejected unsupported internal formatting bound.
- Default bound uses published context ceiling131072;12000 cap rejects before
  HTTP/counter increment/reservation. Regression asserts zero transport calls.
- Post-completion deadline check rejects late final text. Socket timeout20s does
  not contain slow-drip wall time: hard total deadline remains explicitly unresolved.
- Budget helper expects caller-held exclusive lock, not yet enforced by a CLI;
  no live CLI is exposed. Accounting tests use mocked counter/transport only.
- Full durable registry/worker/schema are NOT implemented to circumvent failed gate.
- Existing F1 interrupted/SMTP unresolved/F2–F7/publication/certificates/sidecar preserved.

## Exact A1 changed files (uncommitted)

New8 source/test:

```text
agent_core/__init__.py
agent_core/providers/__init__.py
agent_core/providers/base.py
agent_core/providers/groq.py
agent_core/feasibility.py
agent_core/live_budget.py
agent_core/tests/__init__.py
agent_core/tests/test_provider.py
```

New3 docs:

```text
docs/architecture/A1_EXECUTION_STATUS.md
docs/architecture/A1_PROVIDER_FEASIBILITY.md
docs/architecture/A1_AGENT_CORE_IMPLEMENTATION.md
```

Modified5 living memory (on top of checkpoint, no lost history):

```text
docs/project-memory/CURRENT_STATE.md
docs/project-memory/ROADMAP.md
docs/project-memory/ARCHITECTURE.md
docs/project-memory/AI_INTEGRATIONS.md
docs/project-memory/DECISIONS.md
```

`config/settings.py` remains an existing local modification, not an A1 change.
Worker operations/integrated QA docs deferred because their stages did not start;
this ledger records current operations/evidence rather than invented runtime commands.

## Tests actually executed

QA root `/tmp/ai-a1-offline-4zcd8fdr/`; isolated settings `a1_test_settings` imported
existing source settings then overrides DATABASES (temp NAME, TEST :memory:), private
and public media roots, locmem mail/cache and certificates disabled. Resolved paths
asserted inside QA root before test DB creation. No working DB copy/learner data used.

```bash
.venv/bin/python -B -m unittest agent_core.tests.test_provider -v
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=/tmp/ai-a1-offline-4zcd8fdr:. \
 DJANGO_SETTINGS_MODULE=a1_test_settings .venv/bin/python -B manage.py test \
 agent_core.tests courses.test_ai_guide users.test_password_reset \
 courses.test_f0_access --noinput --verbosity 1
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=/tmp/ai-a1-offline-4zcd8fdr:. \
 DJANGO_SETTINGS_MODULE=a1_test_settings .venv/bin/python -B manage.py check
```

Initial offline23PASS; final25PASS (includes pre-dispatch deny +late response regressions).
Final Django86PASS/0FAIL, includes the25 (not additional111); final repeat after parser
hardening also86PASS. Guide compatibility/auth/access and F0 recovery covered using
mocked providers and synthetic accounts in test client, not real live server/browser.
System check0issues. No A1 migrations created/applied. Existing test migrations only
in isolated test memory, destroyed by test runner.

Frontend from `frontend/`, PATH existing Node24.21.0 NVM:

```bash
node --test --test-isolation=none tests/ai-guide.test.mjs \
 tests/session-isolation.test.mjs tests/password-recovery.test.mjs tests/course-detail.test.mjs
node --test --test-isolation=none tests/*.test.mjs
npm run lint
npm run build -- --outDir /tmp/ai-a1-offline-4zcd8fdr/production-build
```

Focused121PASS. Full first sandbox run653PASS/2FAIL (existing `spawnSync fc-query EPERM`
font cmap checks), same full command with approved sandbox escalation655PASS/0FAIL/0SKIP.
No assertions changed. Lint0errors/warnings; buildPASS1.87s, main510.36kB/gzip152.21kB,
existing>500kB warning unchanged. Output only new QA directory; no emptyOutDir/cleanup.
Logs: `frontend-full.log`, `frontend-full-unsandboxed.log` under QA root.
`git diff --check` / cached check PASS; new untracked source/docs separately whitespace
checked. No browser runs/screenshots/live evidence claimed, no QA servers/workers started.

## Independent security review

Native security_reviewer reviewed checkpoint34 and new A1.1 source. Flagged unproven
framing bound and total deadline. Follow-up static review confirms fail-closed default,
zero-dispatch regression and honest BLOCKED status; total wall deadline remains open.
Reviewer did no writes/DB/tests/API calls. This is not production security certification.

## Next concrete action

Resolve authoritative full prompt bound/tokenizer+template or separately agreed reservation
contract; no dependency install or limit increase without owner approval. Implement hard
remaining wall deadline and enforced exclusive budget ledger lock before any live request.
Rerun offline tests/security review, then resume existing approved synthetic live proof
within unchanged cumulative allowance. Only after actual A1.1 acceptance start A1.2.
Minimal A3 protocol/A8 source+ACL prerequisites for A2 stay in LEARNING_PROTOCOL_V1;
A2 is proposal only. Do not resume F1/deploy/certificates or make further commits.

## Final preservation verification

Checked11843 original path entries again: no missing/unexpected changes; only authorized
living-memory differences.115media entries unchanged; F0 source/report/evidence bytes
preserved. All34 checkpoint blobs/three parent-linked commits verified exactly; HEAD
`01579c0d0c7562886775df820ae5b4a4d6e9956c`, index empty, other user/release refs unchanged.
Final status6modified tracked (5memory +pre-existing settings),87grouped untracked entries.
A1 changes16paths total (8new source/tests +3new docs +5modified memory); no further commits.

- Working SQLite SHA256 `08c1a5333e96a28a5ffae7290666dedcf2a417c9a20042937cb0ed0292566491`.
- Local settings SHA256 `51f5bee5eab4ae1202fe5dbd813e3d22de43389bf228f71a85d51f748c1f3bac`.
- Read-only integrity ok/FK0; Course8 published, Course10 unpublished; policy/issuer false.
- New source/docs whitespace and targeted credential scan PASS; local Markdown links exist.
- No push/deploy/branch switch/real mutations; no QA servers/workers started or unrelated
  processes stopped. No local cleanup/deletion. Test-owned temporary fixtures cleaned by
  their established test helpers only; original excluded materials preserved.

Detailed local verification: `/tmp/ai-a1-checkpoint-kqql19bj/final-verification.json`;
full final Git status `/tmp/ai-a1-offline-4zcd8fdr/final-status.txt`.
Temporary snapshots are not durable recovery archives. Final reusable handoff is this
repository ledger and the provider/implementation reports, not reliance on /tmp.
