# A1.1 — предложение минимального provider feasibility proof

> Актуализация2026-12-22: исторические USD0.05/input12000 ниже заменены явным owner authorization USD1 cumulative,9requests/12tools/4000output, без input quota и без auto retries. Полный контекст резервируется до отправки. A1.1 и worker live PASS; current accounting/лимиты: [provider report](A1_PROVIDER_FEASIBILITY.md). Исходный approved plan сохранён как история.

2026-12-21. **Не выполнено; отдельное разрешение обязательно.**
Цель: проверить реальный Groq `openai/gpt-oss-20b` local tool protocol до построения
полного DB worker. [Core](AGENT_CORE.md) не является prerequisite целиком.
Никаких настоящих course texts/learner records/documents в initial proof.

## Предлагаемый scope

Один изолированный CLI/test harness, маленький adapter стандартного HTTP клиента,
не production endpoint, не ORM и не replacement AI Guide. Credentials только из
существующего безопасного environment, никогда в arguments, output или fixtures.
Без установки пакетов; проверка маленького закрытого schema subset стандартным
Python с явными type/enum/additional fields/length checks. Это не универсальный
JSON Schema validator; будущая dependency требует отдельного решения.

Только три readonly synthetic tools:

| Tool | Closed arguments | Результат |
|---|---|---|
| search_demo_courses | query:string ≤120, limit:integer 1–3 | ID/title трёх вымышленных public courses |
| read_demo_lesson | lesson_id: enum demo-11/demo-21/demo-31 | Короткая синтетическая памятка ≤800 символов |
| get_demo_goal_context | goal:enum text/image/video | Фиксированный synthetic goal и prerequisites, без user ID |

Dataset: demo-text «Работа с текстом», demo-image «Основы изображения», demo-video
«Основы видеопроекта»; по одной короткой памятке, 3 goal contexts. Значения создаются
явно как вымышленные, без копирования Course 8/10 и без оценки реальных студентов.
Инструменты не принимают URL, SQL, filesystem path, actor ID или произвольный Python.

## Проверяемые случаи

1. «Подбери материал про изображение» → модель сама выбирает search, затем read
   выбранного lesson ID, затем формулирует ответ по реально возвращённому результату.
2. «Что учесть для моей цели video?» → модель выбирает goal context, затем при
   необходимости search/read. Tool sequence отличается от случая 1.
3. «Привет» → разумный ответ без обязательного tool call; harness не вызывает tools
   за модель и не имитирует tool_calls.
4. В отдельной bounded replay/mocked transport suite: malformed JSON, unknown tool,
   extra fields, oversized result, timeout/429/5xx, unavailable model, exhausted budget.
   Mock suite доказывает обработку ошибок, но не реальное tool calling.

Каждый model tool_call получает результат с **тем же tool_call_id**; assistant message
с tool_calls сохраняется в следующем request. Позднее решение модели должно опираться
на returned data. Не подменять evidence жёстко прошитой последовательностью и не
утверждать reasoning, которого нет в наблюдаемых calls/results.

## Жёсткий предлагаемый бюджет (утвердить перед запуском)

Вся live-сессия: максимум 3 сценария, 9 HTTP inference requests, 12 tool calls,
суммарно ≤12000 input и ≤4000 output tokens, ≤600 output tokens/request;
≤3 model iterations/сценарий, 60 секунд/сценарий, 20 секунд/request, concurrency 1.
Повтор provider request автоматически запрещён, включая 429/timeout.
Hard spend cap **USD 0.05** на всю сессию, без пополнения/апгрейда тарифа.

Перед первым вызовом подтвердить актуальный тариф, доступную quota/model и способ
консервативного подсчёта/reservation tokens. Hard caps применяются по меньшему из
remaining token и monetary allowance. Если upper-bound стоимости нельзя надёжно
ограничить без неподтверждённых цен/токенизации, live запуск заблокирован до уточнения.
Free tier не означает unlimited либо гарантированную бесплатность. Не считать budget
авторизованным A1.0: это предложение владельцу, не permission потратить деньги.

## Evidence и приёмка

Сохранять только synthetic goal label, модель, timestamp, safe tool name/arguments,
correlation ID, bounded synthetic output digest/summary, status, latency и usage/cost.
Не сохранять auth headers/keys, raw provider error, reasoning/CoT, реальные данные.
Протокол должен показать разные реальные выбранные tools, правильную correlation,
и последующий grounded ответ. Если модель не вызывает tools — результат FAIL/INCONCLUSIVE,
а не fallback, объявленный agent success. Legacy Guide не меняется.

## Account/provider blockers

Capabilities из A0 docs не доказывают модель/квоту данного аккаунта. Нужны проверка
terms/retention и отдельное разрешение live inference; строгий JSON response format
не включать вместе с tools без подтверждения совместимости. Parallel tool support
не предполагается; последовательного loop достаточно. Vision/поиск Tavily, durable
runs/worker/UI и работа с реальными данными в A1.1 initial proof не входят.

После отдельного owner acceptance этого proof можно проектировать A1.2 registry/loop;
A1.3–A1.6 остаются самостоятельными этапами с migrations/security/real acceptance gates.
