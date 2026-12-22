# A1 Integrated QA — 2026-12-22

> Публикуемый checkpoint: raw диагностические JSON, live budget ledger/lock и browser evidence ниже — локальные исторические артефакты, намеренно не включены в Git. Их упоминание не означает доступность из clone. Агрегаты сохранены здесь; свежая проверка и воспроизводимый MOCK: [A1_CHECKPOINT_RELEASE](A1_CHECKPOINT_RELEASE.md).

## Verdict and boundary

A1.1–A1.6 PASS for the isolated, read-only, single-POSIX-worker pilot.
Not production rollout, A2 generation, multi-worker support or a WCAG certification.
No working settings/database activation. Legacy AI Guide unchanged.

| Stage | Result | Evidence |
|---|---|---|
| A1.0-C | PASS (previously completed) | 6cff50d/f6bc56d/01579c0, not repeated |
| A1.1 | PASS | real catalog dependent search/read and different goal-context tool |
| A1.2 | PASS | closed LMS registry,2profiles, bounded model loop, ACL/prompt-injection tests |
| A1.3 | PASS | additive schema, owner APIs/idempotency/events/cache, isolated legacy upgrade |
| A1.4 | PASS | actual separate worker process, CAS/fencing/flock, cancellation/stale/DB-contention tests |
| A1.5 | PASS | real events/history/final answer, safe polling and three localizations |
| A1.6 | PASS | UI→queue→live worker→tab reopen, regression/security/browser evidence below |

## Three evidence categories

**Live**: `A1_LIVE_catalog_2.json`, `A1_LIVE_goal.json`, `A1_LIVE_WORKER.json`.
The first failed403 is also retained, not relabelled success.9attempts total,5tools,
8successful inference calls. Successful2797input/321output/USD0.00059105 computed cost.
First actual usage UNKNOWN, conservative full reserveUSD0.02249824 preserved.
Total conservative USD0.02308929, charged output921. Request headroom0; no further live.

**Mocked deterministic integration**: provider parsing/errors/bounds, different loop
sequences, unauthorized/repeated/injected tools, stale leases/cancel/provider failure,
SIGINT-equivalent KeyboardInterrupt, actual file-SQLite contention, duplicate process
flock, idempotency/quota/cache/ownership, no transaction during provider I/O.
Mocks do not establish model quality or production throughput.

**Actual browser + API**: installed Firefox143 via BiDi, new profile under QA root,
real Vite5291/Django8291/new SQLite/private/public, synthetic accounts/course only.
UI login/create queued → browser tab closed → separately launched actual live worker
→ new tab restored final answer and13events; repeated selection preserved timeline.
Form pending readonly/aria-busy/singlePOST and draft retention/retryUUID were checked
using a controlled700ms XHR delay + one invalid profile payload producing real DRF400.
This fault injection is explicitly synthetic, not a claim of spontaneous network failure.
UI queued cancel/reopen, logout and account switch passed. API probes under other JWT:
run detail/events/cancel404, own list empty, protected lesson403. Private/no-store confirmed.

A separate list-only fault (controlled404) while detail/events continued successfully
verified independent history error and contextual retry. No full mock API was used.

## Browser/layout evidence

`evidence/a1/browser-matrix.json`:60cases =5widths1440/1024/768/390/320 ×2themes
×3languages RU/KK/EN ×2root sizes100/200%. Zero document/component overflow, zero raw
agentActivity translation keys. These are root text scaling, not native browser zoom.
`browser-interactions.json`:320px/root32px document scroll308px, visible solid keyboard
focus; JWT/account switching only through synthetic API, no tokens in evidence.
`browser-reduced-motion.json`:actual matchMedia true in fresh restarted own profile,
320px/200%,zero Agent Activity animations and visible profile focus. No FPS claim.

Final screenshots (actual mounted app):
- `evidence/a1/final-agent-1440-dark.png`
- `evidence/a1/final-agent-1440-light.png`
- `evidence/a1/final-agent-390-dark.png`
- `evidence/a1/final-agent-390-light.png`

Playwright MCP could not launch missing Firefox1588. Existing Firefox1553 launched
through current Playwright but DOM checks timed out; cause not established. No install
or false pass. Existing Firefox143/BiDi worked. Chromium/physical mobile/screen readers
were NOT verified. Headless Firefox graphics/recipe diagnostics are not page-JS proof;
no blanket claim of zero console messages across every state.

## Automated commands/results

QA root `/tmp/ai-a1-full-3fshvuyy`; fresh database never copied real learners.
Temporary `a1_qa_settings` resolved SQLite/private/public under root before any mutation.
Reproducible equivalent now `AGENT_ISOLATED_ROOT=... DJANGO_SETTINGS_MODULE=agent_core.qa_settings`.

- `.venv/bin/python -B -m unittest discover -s agent_core/tests -v` at recovery:
  36provider/budget/deadline tests PASS, before Django-dependent tests were added.
- `manage.py test agent_core.tests`:64PASS with new file-backed test SQLite; includes
  36offline +28runtime. Last4 cover actual SQLite contention, worker interrupt, Architect LMS loop and denied-lesson worker.
- Broader backend run before last4 tests:291run,290PASS/1SKIP/0FAIL. Included Agent Core,
  courses.tests, AI Guide/F0/cache/attachments/video, password reset, assignment/review,
  selection-map, quizzes, certificates and PDF. Last4 separately passed above.
- Focused frontend `node --test --test-isolation=none tests/agent-activity.test.mjs
  tests/session-isolation.test.mjs tests/ai-guide.test.mjs`:78/78PASS.
- Full `node --test --test-isolation=none tests/*.test.mjs`:666/666PASS, final repeat
  after separate history/run/mutation error states. Existing fc-query requires approved
  sandbox execution; no assertions weakened or packages installed.
- `npm run lint`:PASS,0errors/warnings.
- `npm run build -- --outDir /tmp/ai-a1-full-3fshvuyy/production-final`:PASS2.33s.
  Main516.64kB/gzip154.03kB; previous510.36kB warning remains. Lazy AgentActivity5.84kB
  /gzip2.18kB +CSS1.44kB. Not a production performance benchmark.
- `manage.py check`:0issues; `makemigrations --check --dry-run`:no changes.
- `git diff --check` / cached check plus untracked A1 whitespace scan: final result in ledger.

`evidence/a1/migration-evidence.json`: legacy schema installed first, synthetic users,
course/lesson/enrollment inserted, then additive agent0001 applied. All counts unchanged,
3agent tables present, integrity ok/FK0. Fresh test installation independently exercised.
No migration applied to working DB; no mutation/reorder/reimport of course content.

## Operational/performance observations

Create returned queued before worker launch (real UI), not blocking on inference.
One sample authenticated detail roundtrip47ms,539ASCII bytes via local dev proxy:
not a latency SLA.13persisted events,16/page bounded;32/run cap. Poll interval1500ms,
sequential requests; failure backoff3/6/12sec then stop; terminal stops after event drain.
Worker idle1sec (one observed empty cycle5SQL statements), no web threads; external IO outside SQLite write transaction confirmed.
No sustained throughput/concurrency/FPS claims. Single-worker mode only.

## Reviews, preservation and limitations

Native security_reviewer and frontend_reviewer actually ran independent read-only reviews.
Generic JSON reconciliation was rejected/replaced; Architect two-tool real-budget path
regression added; frontend selected-history/loading/error issues fixed and browser tested.
No reviewer independently executed the reported browser/tests; those are main-agent evidence.
One auto-review rejection of broad test truncation caused NO edit/run; exact inspected
patch followed a verified backup. No rejected operation was bypassed.

Working SQLite/settings SHA remain original; Course8 published,Course10 unpublished,
its enabled/issuer_approved policy false. Existing media/canonical content were not written.
Old full-media temporary baseline is unavailable in this session: do not claim a fresh
115-file hash audit. No code path in this task wrote protected/production media.
Index empty, HEAD01579c0, no additional commits/push/branch changes. All new work uncommitted.

Remaining production tasks: explicit data-processing/retention/budget approval, production
app/config onboarding and migration authorization, PostgreSQL before concurrent workers,
shared quotas/retention operations. No automatic cleanup. F1/SMTP and F2–F7 retained,
Course10 publication/certificate activation and Impeccable sidecar sync separate.
A2 handoff only: approved typed Learning Protocol + ACL/source-reference validation and
minimal Knowledge retrieval must precede personal-path generation; A2 not started.
