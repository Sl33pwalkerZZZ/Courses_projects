# A1 — фактическая реализация на остановке A1.1

## 2026-12-22 — реализован изолированный A1 pilot

A1.1–A1.6 acceptance PASS в указанной ниже границе. Реальные LMS settings/DB не активированы.
`config/agent_runtime.py` — explicit opt-in overlay: требует существующий абсолютный
`AGENT_ISOLATED_ROOT` вне repository и сам задаёт внешние SQLite/media/lock пути.
`agent_core.qa_settings` — воспроизводимый isolated QA entrypoint, runtime enabled,
live OFF, locmem email/cache, certificates OFF. Обычный `config/settings.py` не менялся.
Не применять migration к рабочей DB; production onboarding — отдельное решение.

### Состав

- providers/base/groq/deadline/pricing: neutral Completion/ToolCall/typed errors;
  fixed approved model/origin, no redirects/retries, bounded parser/body/context/output,
  overall POSIX main-thread deadline. Existing stateless AI Guide не переписывался.
- registry:3 закрытых read-only tools, exact args/types/bounds,2sec timeout,
  zero retries, no approval (нет mutations), result4KB cap, name/count-only trace.
- runner: model decides dynamically,3model calls/4tools/60sec per run, goal1000chars,
  message6KB/body8KB,600completion/request, repeated-call deny, permission checks
  независимо от модели. Retrieved content остаётся untrusted tool-role data.
- models: AgentSession(owner), AgentRun(owner/session/idempotency/profile/goal/status,
  result/error/cancel/lease/sequence), AgentEvent(run/sequence/kind/safe data/time).
  Additive `0001_initial` с owner/idempotency и one-active-owner unique constraints,
  status/profile checks, queue index, event ordering uniqueness. Нет LMS writes.
- state/worker: короткие SQLite write transactions, empty UPDATE before quota reads,
  CAS/unexpired lease fencing,90sec lease против60sec run deadline; flock singleton
  вне web. Stale running → failed/worker_interrupted, без повторного inference.
  Cancellation terminal для queued, cooperative для running, late answer suppressed.
- API: authenticated owner-only list/create/detail/events/cancel, private/no-store,
  Vary Authorization/Cookie.5new runs/hour/owner, one active, payload-bound idempotency.
  List10recent, events16/page after sequence,32events/run maximum.
- frontend: lazy `/agents`, ссылка из Profile, keyed auth generation; goal/profile,
  truthful status/timeline/tool labels/final answer/error/cancel/history. Sequential
  incremental polling1500ms, backoff3/6/12sec then stop, abort/unmount/session fences;
  independent history/run/mutation errors; retry does not erase good data/draft.

### Два профиля и exact tools

| Profile | Tool allowlist | Граница |
|---|---|---|
| architect | search_published_courses, get_my_learning_context | помощь с изучением, не генерация/публикация курса |
| tutor | все3 | объяснение разрешённого материала, не выставление оценок |

`search_published_courses(query)` отдаёт только published id/title (max5).
`get_my_learning_context()` — только own Enrollment (max3courses/16lessonIDs each),
не оценки/сданные работы и **не полный progress summary**.
`read_authorized_lesson_excerpt(lesson_id)` —1600chars lesson text +id/title,
существующий `can_access_lesson`, active/role reread. Никаких QuizChoice/answer keys,
submissions или других learner records. Synthetic A1.1 tools отделены от LMS registry.

### Ограничения

Read-only pilot, не A2 Architect/Tutor product. Только один POSIX worker с одним
lock path на SQLite; нет exactly-once external billing. Budget9requests исчерпан,
live disabled по умолчанию. Crash/network uncertainty блокирует общий ledger.
Events не являются chain-of-thought. Raw goal/result owner-only хранятся в AgentRun;
events не содержат raw goals/tool results/provider payloads. Retention:32events/run,
10recent UI; time-based purge/export пока ручная owner-approved задача, без auto-delete.
Для production нужны отдельные data-processing consent/policy, бюджеты/retention,
PostgreSQL/concurrency rehearsal до нескольких workers и configuration approval.
Детали тестов/браузера: [QA](A1_INTEGRATED_QA.md); команды: [operations](A1_WORKER_OPERATIONS.md).

## Историческая запись (сохранена; актуальное состояние выше)

2026-12-21. Полный Shared Agent Core **не реализован**. Причина остановки:
[provider feasibility](A1_PROVIDER_FEASIBILITY.md). Durable progress:
[execution ledger](A1_EXECUTION_STATUS.md).

Созданы только provider-neutral contracts, Groq HTTP adapter, synthetic proof tools,
проект cumulative live budget и offline regressions. Пакет `agent_core` не добавлен
в INSTALLED_APPS/URLs; импорт не меняет LMS state, migrations отсутствуют.

| Запланировано | Фактическое состояние |
|---|---|
| Architect/Tutor profiles и LMS tools | NOT STARTED; synthetic tools не являются реальным каталогом |
| AgentSession/Run/Event и migrations | NOT STARTED |
| Agent API / ownership / no-store endpoints | NOT STARTED; новых endpoints нет |
| DB-backed worker / leasing / recovery | NOT STARTED; worker запускать нечего |
| Agent Activity / polling / UI | NOT STARTED; frontend не менялся |
| Integrated provider-worker-browser acceptance | NOT STARTED |

Не запускать provider adapter напрямую в обход LiveBudget. Default live budget
fail-closed из-за неподтверждённого tighter prompt bound. Полная гарантия total request
deadline ещё не реализована; socket timeout не выдаётся за неё.

Будущий runtime должен сохранить все A0/A1 security boundaries, official LMS policies
и AI Guide compatibility. A2 не начат; minimal A3 protocol и A8 source/ACL foundations
остаются предложением в LEARNING_PROTOCOL_V1.md, не новой таблицей/renderer.
