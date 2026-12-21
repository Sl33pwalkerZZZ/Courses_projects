# AI Courses 2.0 — архитектурный baseline A0 / A1.0

Дата: 2026-12-21. Основание: read-only A0 и решение владельца A1.0.
Это утверждённое направление разработки, **не реализованная агентная платформа**.
Текущий checkpoint: `design/d6-learning-profile`, `5eaa04b`.

## Как читать baseline

- **СУЩЕСТВУЕТ** — проверенный исходный код, не доказательство production deployment.
- **ПРОВЕРЕНО** — ограниченная проверка репозитория/SQLite в A0/A1.0.
- **УТВЕРЖДЕНО** — архитектурное направление, разрешённое для планирования.
- **ПРЕДЛОЖЕНИЕ** — детали будущей реализации, требуют отдельной задачи.
- **НЕ ПРОВЕРЕНО** — provider/account/runtime capability не испытана здесь.

Распределение документов: [Agent Core](AGENT_CORE.md),
[Learning Protocol](LEARNING_PROTOCOL_V1.md), [threat model](AI_THREAT_MODEL.md),
[A1.1 feasibility](A1_1_FEASIBILITY_PLAN.md), [checkpoint](A1_0_CHECKPOINT_PLAN.md).
Текущий порядок этапов — [ROADMAP](../project-memory/ROADMAP.md).

## Что уже существует и переиспользуется

| Область | Проверенные исходники | Граница переиспользования |
|---|---|---|
| Учётные записи / JWT | `users/models.py`, `frontend/src/api.js`, `frontend/src/utils/authSession.js` | Один User и текущая session-generation isolation; не новая аутентификация |
| Официальный контент | `courses/models.py`, `courses/permissions.py`, `courses/views.py` | Course → Module → Lesson, реальные enrollment/author/admin permissions |
| Progress / assignments | `progress/models.py`, `progress/services.py`, `progress/submission_files.py` | Явное завершение урока; review/revision/history и защищённые файлы сохраняются |
| Quiz / сертификат | `quizzes/services.py`, `quizzes/serializers.py`, `certificates/services.py` | Оценивание и eligibility остаются детерминированными и официальными |
| Studio | `studio/services.py`, `studio/views.py`, `studio/section_renames.py` | Human review, fingerprints, publication permissions, dirty-save guards |
| Защищённые медиа | `courses/media.py`, `courses/video.py` | Grants/cookies/TTL/revoke/Range и текущая проверка доступа |
| AI Guide | `courses/ai_guide.py`, `courses/ai_guide_views.py`, `frontend/src/components/learning/AIGuide.jsx` | Статeless Groq explanation, не агент/tool loop и не полноценный RAG |
| Production settings | `config/production.py` | Source существует; реальный deployment, HTTPS/proxy/storage/SMTP требуют проверки F6/F7 |
| UI | `DESIGN.md`, `frontend/src/styles/v2-tokens.css` | Obsidian / Frost / Aqua, RU/KK/EN, обе темы, reduced motion и accessibility |

Guide уже вызывает Groq по фиксированному HTTPS endpoint стандартным Python HTTP-клиентом.
Default model — `openai/gpt-oss-20b`; это имя модели в Groq, не интеграция OpenAI API.
Существующий контракт `/api/ai-guide/` и `{answer}` сохраняется.
Вход ограничен текущим разрешённым lesson text; нет retrieval/tool calls/истории на сервере.
Не передавать в будущий Tutor сырые QuizAttempt responses: ответы могут содержать
ключи после отправки; текущий студентский доступ не равен разрешению внешней обработки.

## Утверждённая целевая схема

```text
React/Vite — существующий LMS + будущий Agent Activity
                    │ JWT / polling
Django/DRF modular monolith
  official LMS services (без изменения полномочий)
  AI Course Architect ─┐
  AI Tutor ────────────┴─ shared lightweight Python Agent Core
                          │ tool registry + policy + validated data
                          ├─ permission-aware lexical retrieval
                          ├─ deterministic Learning Engine
                          └─ provider adapter / один DB-backed worker
SQLite: isolated development / initial pilot
PostgreSQL: оценить до concurrent production workers
```

Два специализированных агента используют общие runner/provider/tools/events,
но разные server-owned capabilities. Student Architect строит **личный путь**, не
официальные Course/Module/Lesson. Instructor Architect позже создаёт draft вне
официального контента; применение проходит через существующий Studio review/save.
AI Guide постепенно становится совместимой точкой входа Tutor; второй независимый
чат с конкурирующим состоянием не вводится.

## Утверждённые решения и ограничения

1. Модульный Django-монолит, лёгкий custom Python Core; LangGraph пока не нужен.
   Сравнить заново, если сложность checkpoint/recovery обоснует dependency.
2. Один DB-backed worker и polling; никакого network wait внутри DB transaction.
   SQLite допустима для pilot, но не обещает row locks или concurrent production throughput.
3. Детерминированный Learning Engine и валидированный protocol с predefined React blocks.
   Модель не генерирует исполняемые страницы и не меняет official grading/progress.
4. Lexical retrieval с permission filtering **до** выдачи контекста модели.
   Semantic retrieval/embeddings — только после evaluation качества RU/KK/EN.
5. Tavily — первый кандидат web search, не подключённый сервис. Account, стоимость,
   лицензии результатов, внешняя обработка и API calls требуют разрешения.
6. Vision — отдельный capability-aware adapter позже. Текстовая модель не получает
   screenshots и не должна заявлять, что просмотрела видео или проверила проект.
7. Никаких RL, shell/eval/произвольного SQL/сетевого fetch как универсальных tools,
   автоматической генерации видео, autopublish или certificate issuance агентом.
8. Миграции/зависимости/paid calls/передача внешних данных/production changes
   не разрешены архитектурным baseline.

## Предлагаемые модели, не созданные таблицы

| Вводить не раньше | Предложение | Назначение |
|---|---|---|
| A1.3 | AgentSession / AgentRun / AgentEvent | owner, idempotent request, state, bounded result и последовательные safe events |
| A2 | PersonalLearningPath / LearningPathRevision / LearningPathUnit; AgentApproval при наличии действий | Личный versioned план, ссылки на разрешённые источники, точное подтверждение |
| A3 | LearningSession / LearningBlockAttempt | Formative результаты отдельно от официальных попыток |
| A7 | CourseGenerationDraft / CourseDraftRevision | Проверяемые преподавателем drafts, не autopublish |
| A8 | KnowledgeDocument / KnowledgeChunk / KnowledgeIndexVersion | provenance, ACL и версия индекса |

Пока не нужны отдельные PersonalGoal, AgentArtifact и универсальная executable
LearningBlock-модель: поля path, bounded result и typed JSON достаточно для проверки.
Схема и retention утверждаются на соответствующем этапе, не здесь.

## Что не доказано

A0 исследовал официальную документацию Groq о local tool calling/strict JSON,
но не выполнял live inference. Model listing не доказывает availability/квоту в
конкретном аккаунте. Совместимость tool calling и structured response проверяется
отдельно; не считать строгий JSON-режим автоматически совместимым с tools.
RU/KK retrieval, vision, стоимость, provider retention, production topology и SMTP
не проверены. F1 прерван; Course 10 не объявляется готовым к публикации этим baseline.

## Сохранение F-фазы

D6–D8 сохранены двумя commits `0ac92a9` / `5eaa04b`. F0 ещё uncommitted;
production recovery mail не принят. F1 content/media/browser audit прерван,
описание Course 10 требует отдельной правки. F2/F3/F4/F6/F7 остаются самостоятельными
задачами. Требования F5 (grounded объяснения, guidance, feedback без answer keys)
переносятся в A4/A8, не удаляются. Impeccable sidecar sync — отдельно.

## Источники A0

Проверенные в A0 официальные страницы (не live provider test):
[Groq tools](https://console.groq.com/docs/tool-use/overview),
[local tool loop](https://console.groq.com/docs/tool-use/local-tool-calling),
[structured outputs](https://console.groq.com/docs/structured-outputs),
[20b](https://console.groq.com/docs/model/openai/gpt-oss-20b),
[SQLite WAL](https://www.sqlite.org/wal.html), [FTS5](https://www.sqlite.org/fts5.html),
[PostgreSQL locking](https://www.postgresql.org/docs/current/sql-select.html),
[Tavily](https://docs.tavily.com/documentation/api-reference/endpoint/search).
Это ссылки на исследование A0; заново capabilities и тарифы в A1.0 не проверялись.
