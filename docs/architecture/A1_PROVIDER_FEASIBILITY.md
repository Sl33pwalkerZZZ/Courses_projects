# A1.1 — Provider Adapter / feasibility

> Публикуемый checkpoint: raw диагностические JSON, live budget ledger/lock и browser evidence ниже — локальные исторические артефакты, намеренно не включены в Git. Их упоминание не означает доступность из clone. Агрегаты сохранены здесь; свежая проверка и воспроизводимый MOCK: [A1_CHECKPOINT_RELEASE](A1_CHECKPOINT_RELEASE.md).

## 2026-12-22 — A1.1 PASS; integrated worker live PASS

Использован только `openai/gpt-oss-20b` через существующий Groq account;
SDK/dependencies/model/billing не менялись. Оригинальный POST403 сохранён как
неуспешная попытка с UNKNOWN actual usage. Точный ответ того POST не сохранялся,
поэтому нельзя объявить доказанной конкретную account/network причину.

Read-only `/models`: default Python client403 с edge1010; identifying client200.
Повторная same-opener/`AI-Courses-A1/1.0` проверка200 + model listed; затем изменённый
клиент успешно выполнил8 inference calls. Это подтверждает рабочую конфигурацию
клиента, а не отмену provider permission policy. Ошибки не обходятся redirect/retry.

Удалена общая arbitrary-JSON settlement. Однократная owner-authorized recovery
закреплена exact original ledger/row/evidence, работает под flock, не выдаёт hash
за независимую provider attestation. Полный первый ceiling сохранён, replay denied.
Будущие ошибки получают request UUID/model/payload SHA и прямой HTTP receipt;
неопределённое usage оставляет pending и блокирует дальнейшую отправку.

Live evidence:
- `A1_LIVE_catalog_2.json`: model-selected search → returned lesson ID → read → final fact;
- `A1_LIVE_goal.json`: другой goal выбрал context tool → grounded prerequisites;
- `A1_LIVE_WORKER.json`: UI queue → actual DB worker → own enrolled context → authorized
  synthetic lesson → final answer;13 persistent safe events. Это не mock provider.

Cumulative ledger:9/9 inference attempts (1denied +8success),5/12 tools.
Known actual successful usage2797input/321output, computed on-demand USD0.00059105.
First request usage UNKNOWN: full131072input/600output/USD0.02249824 charged conservatively.
Total conservative accounting:133869input/921output/USD0.02308929, pendingfalse.
Monetary headroom USD0.97691071, output3079/tools7, но requests remaining0:
**никаких дополнительных live calls без нового owner authorization**.

Цена0.17/0.36 USD/M, context131072 повторно сверены2026-12-22 по
[official model page](https://console.groq.com/docs/model/openai/gpt-oss-20b).
[403 semantics](https://console.groq.com/docs/errors). Public price check перед
каждым inference, full-context reservation до network. No cached-token discount.
Fresh64 AgentCore tests PASS (36adapter/budget/deadline +28runtime), main-thread
POSIX deadline/flock реально проверены. Это pilot, не production multi-worker proof.

## Историческая запись (сохранена; актуальное состояние выше)

## Resume — revised policy / prerequisites verified

Owner explicitly revised cumulative allowance to USD1.00,9requests/12tools/4000output,
no input-token quota and no live retries. Full context131072 input +600output at
USD0.17/M +USD0.36/M reserves **USD0.02249824** before each request, not an estimate
of actual prompt length. Prompts/schema/results remain small and separately byte-limited.
Official model/pricing page is reread and checked before EVERY reservation/inference;
changed/unreadable prices stop before inference. No cache discount assumed.

Supported execution: POSIX CPython **main-thread** CLI or future single-process worker;
SIGALRM/setitimer bounds open/read/TLS/slow-drip, nested owned scopes preserve earliest
request/proof deadline. Nonmain thread/existing foreign timer fail closed. Shared stable
`A1_LIVE_USAGE.json.lock` inode flock covers reread→pricing→reservation→network→reconcile;
atomic replace+fsync file/directory, corruption/missing established ledger/pending uncertain
request deny further sends. Never replace/delete the lock or ledger to reset allowance.
This is a bounded local proof mechanism, not a distributed production spending service.

Offline31PASS including real synthetic loopback slow-drip and cross-process lock.
Native security_reviewer reread implementation and found no pre-live blocker; no tests/API
calls by reviewer. Local socket test needed sandbox escalation, not package installation.
Current live usage still0 at this revision; next action is one catalog proof. Current
protocol implementation unchanged for existing AI Guide; no real course/learner content.

## Previous blocked attempt (historical; superseded by resume policy)


2026-12-21. **BLOCKED перед первым live request.** Offline implementation частично
готова, реальная agenticity не доказана. [Ledger](A1_EXECUTION_STATUS.md).

## Реализовано, не включено в LMS runtime

`agent_core/providers/base.py`: provider-neutral Completion/ToolCall и typed error.
`providers/groq.py`: стандартный HTTP, fixed HTTPS endpoint, approved20b, configurable
bounded timeout, messages/tools/IDs/usage/finish reason; no retries/redirects/logging,
no SDK и no raw reasoning в результате. Legacy `courses/ai_guide.py` не менялся.
`feasibility.py`: три закрытых readonly synthetic tools и bounded iterative proof.
Catalog выдаёт lesson ID, которого не было в user goal; read возвращает synthetic fact.
Результат с исходным tool_call_id возвращается в следующую model decision. Tool sequence
не прошита; offline tests используют явно mocked decisions, не live evidence.
`live_budget.py`: durable reservation before send, cumulative counters и uncertain
pending blocks restart. Это ещё не production cost ledger/worker/service.

## Официальные источники, проверены 2026-12-21

- [Model20b](https://console.groq.com/docs/model/openai/gpt-oss-20b): text input/output,
  Tool Use; on-demand input USD0.17/M, output USD0.36/M. Cached-input скидка в оценке
  не используется. Model docs не доказывают availability конкретного аккаунта.
- [Local tool protocol](https://console.groq.com/docs/tool-use/local-tool-calling):
  tool_choice auto/required/none/function, assistant tool_calls, correlated tool result.
  Proof предполагает auto, не force-tool и не built-in Browser Search/Code Execution.
- [API reference](https://console.groq.com/docs/api-reference): max_completion_tokens,
  include_reasoning false, supported low reasoning effort20b и on_demand tier.
- [Prompt caching / usage](https://console.groq.com/docs/prompt-caching): prompt_tokens
  отражает полный prompt, cache hits отдельно. Проверяются prompt/completion/total usage;
  reasoning не сохраняется, completion usage учитывается полностью.

## Блокер upper bound — предотвращён запрос, не provider failure

В исходном draft предлагался bound `len(payload UTF-8)+2048`. Независимый native
security_reviewer обоснованно отклонил его: byte-level tokenizer аргумент не доказывает
ограничение provider-internal tool schema/chat formatting. Проверка usage после ответа
не предотвращает уже состоявшееся превышение. Эвристика удалена до live dispatch.

Единственная использованная сейчас документированная безопасная общая граница —
context window131072 tokens; она превышает owner-approved **12000 cumulative input**.
Поэтому default LiveBudget выдаёт `budget_input` **до сохранения reservation/HTTP**.
Regression проверяет transport.call_count0. Монетарный лимит не увеличен.
Test-only counter5000 проверяет accounting с mock transport, не сертифицирует live bound.

Локально tiktoken/tokenizers/transformers не установлены. Новых пакетов не установлено.
В просмотренной Groq API reference не установлен authoritative preflight count/upper-bound
контракт для полного messages+tools. Нельзя путать Groq с xAI/Grok tokenize endpoint.
Не делался «маленький пробный» billable запрос для калибровки: он уже должен проходить gate.

Для снятия блокера нужен проверяемый tighter bound с полным versioned chat/tool template
и tokenizer либо отдельное решение владельца по допустимому reservation contract/лимитам.
Одна установка tokenizer без учёта server-side formatting не доказывает full prompt bound.
Использовать первую live стоимость как разрешение дальнейших запросов нельзя.
Credentials/account availability не проверялись live, так как budget gate не пройден.

## Deadline review

Поздний финальный результат (>60s) теперь отклоняется regression-covered проверкой после
model completion. Socket timeout20s не является доказательством total wall-clock bound
при slow-drip response. До live нужен deadline-aware transport/process containment,
ограниченный оставшимся временем; это открытый пункт, не скрытый PASS.

## Дополнительная предпосылка перед live

Документированный caller-held exclusive file lock для общего usage ledger ещё не
подключён отдельным CLI runner. Перед live требуется enforce single-process scope
или реализовать lock; default budget сейчас запрещает отправку в любом случае.

## Usage / acceptance

Live inference requests0; tools0; input0; output0; estimated spend **USD0**.
Нет live tool-call IDs/answers/screenshots, поскольку live request не состоялся.
A1.1 acceptance BLOCKED; A1.2–A1.6 NOT STARTED. Обязательный live gate не обходится.
Ни реальные course texts, ни student records, ни private docs не отправлялись.

Точные команды и финальные test counts — в ledger. F1/SMTP/certificates/publication
остаются отдельными задачами. Повтор live proof разрешается только после устранения
upper-bound/deadline blockers, повторного offline review и сверки cumulative usage.
