# Shared Agent Core — утверждённые границы и проект реализации

2026-12-21, A1.0. **Core ещё не реализован.** Контекст и existing LMS:
[A0 baseline](A0_AI_COURSES_2_ARCHITECTURE.md). Протокол:
[Learning Protocol](LEARNING_PROTOCOL_V1.md). Угрозы: [threat model](AI_THREAT_MODEL.md).

## Разделение ответственности

- ProviderAdapter: bounded HTTP, capability declaration, model messages/tool calls,
  нормализованные errors/usage; без бизнес-авторизации внутри модели.
- AgentPolicy: server-owned actor/role/session/course scope, budgets и allowlist.
- ToolRegistry: точное имя, closed JSON input schema, permissions, handler,
  output schema/size cap, timeout и effect classification.
- Runner: model-selected calls → validation → authorization → execution →
  correlated result → следующее решение модели; не фиксированная цепочка всех tools.
- Persistence/worker: owned runs/events, idempotency, leasing, cancellation/recovery.
- Activity UI: краткие проверенные события, не chain-of-thought и не raw prompts.

User ID, role, enrollment и credentials задаются сервером. Их нельзя принимать из
LLM arguments. Каждый tool проверяет доступ заново; initial authorization не вечна.
Анонимный public catalog не означает свободный доступ к lesson text.

## Две ступени проверки

**A1.1** — маленький синтетический live proof с отдельным разрешением, без полной
production runtime и без ORM-tools. См. [детальный план](A1_1_FEASIBILITY_PLAN.md).
Mock проверяет обработчик, но не подтверждает реальный model-selected tool call.

**A1.2–A1.6** — будущий durable bounded runtime. Предлагаемый read-only vertical slice:
`search_published_courses(query, limit)`,
`read_authorized_lesson_excerpt(lesson_id, section)`,
`get_my_learning_context(course_id)`. Это **не** initial A1.1 synthetic dataset:
подключение реальных данных потребует отдельного data-processing approval и ACL tests.

## Предлагаемый конечный автомат

`queued → running → succeeded | failed | cancelled | timed_out`.
`awaiting_approval` добавлять только с реальным approval-dependent действием.
Transitions атомарные, monotonic event sequence, result ограничен схемой/размером.
Повтор клиентского UUID owner-scoped возвращает тот же run, не новую оплату.

Worker захватывает короткую lease в транзакции, выходит из неё до вызова провайдера.
Claim epoch/fencing token обязателен для записи результата: старый worker после
lease expiry не может завершить новый run или повторить side effect. Recovery
различает безопасный retry и неизвестный исход внешнего вызова. Не обещать
exactly-once billing: provider мог обработать запрос до потери соединения.
SQLite pilot: один worker, CAS/unique constraints, не SELECT FOR UPDATE как гарантия.
Перед несколькими production workers — PostgreSQL и concurrency rehearsal.

Cancel запрещает новые tool calls и подавляет поздний результат; остановка локального
HTTP не доказывает отмену внешней оплаты. Все retries bounded; mutation retries
требуют отдельного idempotent receipt. На данном первом slice mutations запрещены.

## Предлагаемые runtime ограничения (уточнить в реализации)

- Не более 4 model requests и 6 tool calls на run, 90 секунд wall time.
- Не более 1000 completion tokens на model request; ограниченный context/result.
- Один активный run на пользователя и один локальный worker в pilot.
- Независимый hard token/cost budget, concurrency и rate limits; завершение до
  превышения, а не уведомление после неограниченного loop.
- Provider ошибки: safe public code, не credential/raw body; timeout/cancel и
  schema failure дают terminal или явно ограниченный retry.

Эти числа относятся к проекту full runtime. У A1.1 более строгий отдельный бюджет.

## Persistence и транспорт

AgentSession/Run/Event создаются только на A1.3 после schema review. Session owner
и клиентская session generation защищают от смены аккаунта. Polling через текущий
JWT-клиент; no-store/Vary на персональных responses. Никаких JWT/grant-токенов в URL.
SSE позже требует отдельного auth design, native EventSource без headers не повод
переносить JWT в query string. Events содержат tool label/status/source IDs/usage,
не скрытые рассуждения, student answers, provider secrets или полные документы.

## Approval и отдельные агенты

Архитектор студента меняет только личный path. Архитектор преподавателя выдаёт draft;
публикация, quiz keys, оценки и сертификаты остаются у existing LMS services.
Если вводится AgentApproval: owner/action/revision/content hash/expiry/single-use,
повторная проверка роли и scope непосредственно в effect transaction. Approval
общего чата не является разрешением произвольных действий модели.

## Интеграционные критерии A1.6

Реальный model tool loop на согласованных данных; account A→B isolation; unauthorized
course/tool denied; expired lease/restart/cancel/retry bounded; safe polling/events;
нулевые official LMS writes; legacy AI Guide/API, captions и drafts не регрессируют.
Наличие Agent Activity анимации само по себе не доказывает агентность.
