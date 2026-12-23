# Roadmap

## Обновление 2026-12-23 — Course Generator MVP

Уточняет таблицы ниже, не отменяя их. Минимальные версии реализованы и приняты на MOCK:

| Этап | Что готово | Что осталось |
|---|---|---|
| A2, A7 | личная программа; черновик курса и перенос в Studio | LIVE: малая выборка PASS; курс из 10 занятий |
| A3, A5 | схемы, шесть видов блоков, проверка ответов, прогресс | другие виды блоков по потребности |
| A4 | Tutor и ограниченная адаптация | LIVE: объяснение PASS, изменение программы не проверено; объединение с AI Guide |
| A6 | практический режим по тексту (Blender) | другие программы; vision только отдельным решением |
| A8 | реестр источников с доступом, адаптер веб-поиска | LIVE-поиск, расширение конспектов |

До показа 28 декабря: новый лимит LIVE для показа, решение о push. F1, F2, F4, F6, F7, F8, A9 и A10
без изменений. План: [журнал исполнения](../architecture/COURSE_GENERATOR_MVP_EXECUTION.md).

## Единый продуктовый план — checkpoint 2026-12-22

Этот раздел актуальнее исторических статусов ниже. План не разрешает публикацию,
paid calls, включение сертификатов или deployment. Нет распределения по сотрудникам.
Основная актуальная разработка — `design/d6-learning-profile`; `master` объединяется
только после отдельного решения. A1 read-only pilot завершён, A2–A10 не реализованы.

### Обязательства к 28 декабря 2026

Обязательный результат — воспроизводимый source checkpoint, понятный README,
согласованные F1/F2 решения и измеримые gates следующего инкремента. Публичный
production и вся A2–A10 программа не обещаются к этой дате без прохождения gates.

| Этап / статус | Зависимости | Результат | Критерий готовности |
|---|---|---|---|
| Checkpoint / выполняется | reviewed A1 + безопасный Git manifest | реализация и документация в существующей ветке origin | clean-clone проверки, remote HEAD == local, исключены secrets/data/ledger |
| F1 / прерван, восстановить | сохранённый content/media evidence, owner scope | завершённый Course10 content/readiness audit | проверены источники/оценивание/9видео, устранены подтверждённые блокеры; без автопубликации |
| F2 / решение владельца ожидается | issuer/global/policy/trusted origin | явный режим сертификатов и план текста116 | отдельная isolated issuance/owner PDF/negative QA; live issuance без approval запрещена |
| A2 + минимальные A3/A8 / план | A1 acceptance, protocol/source ACL contracts | узкий vertical slice личного versioned плана | schema/provenance/ACL, synthetic browser QA, budget/data approvals до live; не official course mutation |

Если F1/F2 или data/budget gates не готовы к28.12, результат — честный BLOCKED с
конкретным недостающим решением, не декларация production readiness по старым тестам.

### Последующее развитие (после принятия предыдущих gates)

| Этап / статус | Зависимости | Результат | Критерий готовности |
|---|---|---|---|
| A3/A5 / план | typed minimal protocol из A2 | deterministic learning engine и interactive templates | воспроизводимые formative checks, session recovery, разделение official progress |
| A4 / план, продолжение F5 | A3/A5, permission-safe sources | grounded Tutor и bounded adaptation вместо параллельного чата | объяснение/feedback без answer keys и подмены instructor review, quality/cost eval |
| A6 / план | A4, проверенные software sources/version | practical software mode | достоверные операции/контекст версии, explicit vision approval, безопасный feedback |
| A7 / план | A2/A3, Studio review | instructor architect создаёт reviewed drafts | explicit apply, no autopublish, существующие данные/оценки сохраняются |
| A8/A9 / план | source ACL foundations, устойчивые events | расширенный knowledge/RAG + scoped event triggers | provenance/versioning/ACL eval, idempotent triggers, limits и human authority |
| F6 / не подтверждён production | приложение и инфраструктурные решения | security/SMTP/storage/backup/worker readiness | HTTPS/private media/shared limits/restore/recovery/load checks; PostgreSQL до concurrent workers |
| A10/F4/F7/F8 / план | все acceptance gates + отдельная owner authorization | финальная QA, разрешённые publication/deployment, release/handoff документы | интеграционные browser/security/cost тесты, observability/rollback/runbook, реальный smoke после отдельно разрешённого deployment |

F8 здесь — финальный документированный handoff/эксплуатационная приёмка, а не новая
скрытая функция. F4 publication и F7 deployment не выполняются автоматически.
История D/F/A решений ниже сохранена; старые «не начато» не отменяют новые A1 результаты.


## A1 recovery/continuation completed — 2026-12-22

**A1.1–A1.6 PASS для isolated read-only single-worker pilot**, не production rollout.
Ветка `design/d6-learning-profile`, HEAD `01579c0`; checkpoint commits не повторялись,
дополнительных commits/staging/push нет. Реализованы закрытые LMS tools/2profiles,
bounded loop, owner-only persistent runs/events API, additive migration, fenced worker
и `/agents` Activity с RU/KK/EN/session-safe polling. Local settings/DB не активированы:
explicit external-root QA settings overlay, live OFF по умолчанию.

Live9/9attempts,5tools;8success+первый403 с UNKNOWN actual usage. Полный первый резерв
USD0.02249824 сохранён; known successful2797input/321output/USD0.00059105;
total conservative USD0.02308929/output921. Request headroom0 — больше live не выполнять.
A1.1 catalog и goal live PASS; real UI queue→actual worker→permitted synthetic lesson
→grounded answer/13events→reopen PASS. Никакие реальные student data не использованы.

Fresh frontend666PASS; focused78PASS; backend291run/1skip/0fail плюс последние4runtime
теста в отдельном64PASS AgentCore прогоне. Lint/build/check/migration consistency PASS.
Actual Firefox143/BiDi60layout states PASS, pending/failure/retry/cancel/account isolation,
320/200%/keyboard/reduced-motion PASS. Chromium/AT не проверялись. Native security and
frontend read-only reviews проведены; найденные проблемы устранены. Подробно:
[A1 QA](../architecture/A1_INTEGRATED_QA.md), [implementation](../architecture/A1_AGENT_CORE_IMPLEMENTATION.md),
[operations](../architecture/A1_WORKER_OPERATIONS.md), [ledger](../architecture/A1_EXECUTION_STATUS.md).

A2 не начинается; production/data-processing/retention/budget approval отдельно.
F1 interrupted/SMTP unresolved/F2–F7, Course10 publication/certificates и sidecar sync сохранены.
Рабочая SQLite/settings hashes unchanged; Course8 published,Course10 draft/policy off.

## Исторические состояния (новый статус выше имеет приоритет)

## A1 FULL — фактическая остановка (2026-12-21)

A1.0-C PASS: approved 21/1/12 commits `6cff50d` / `f6bc56d` / `01579c0`. A1.1 partial adapter/offline tests, live gate **BLOCKED** до tighter full prompt token bound и total-deadline containment; live usage0/USD0. A1.2–A1.6 NOT STARTED, A2 не начинается. Next action — resolve documented pre-dispatch bound/lock/deadline, rerun offline security review, then resume already-authorized synthetic proof within unchanged cumulative caps. [Ledger](../architecture/A1_EXECUTION_STATUS.md). Ни F1, ни SMTP/deployment/publication/certificates не завершены этой остановкой.

## Актуальный маршрут A1.0 / F-фаза — 2026-12-21

Этот раздел имеет приоритет над историческими «не начато» ниже. D6–D8 сохранены в `0ac92a9` и `5eaa04b`; F0 реализован, но не закоммичен. F1 был начат и прерван, не завершён и здесь не возобновляется. [Архитектурный baseline](../architecture/A0_AI_COURSES_2_ARCHITECTURE.md) утверждён для planning, не для автоматического implementation.

### Сохранённые F-задачи

| Этап | Реальное состояние / следующий gate |
|---|---|
| F0 | Отдельный review/checkpoint source и docs; production SMTP, trusted origin, shared limiter и delivery durability не проверены/не решены |
| F1 | Прерванный Course 10 content/media/browser audit; восстановить evidence и завершить отдельно; исправить course-wide description по отдельному approval |
| F2 | Отдельное решение по issuer/global/policy и изолированная проверка сертификатов; disabled сохраняется |
| F3 | Финальная Git/integration/release версия только после review и явного разрешения |
| F4 | Только отдельное owner authorization публикации Course 10 и проверки двух настоящих публичных курсов |
| F5 → A4/A8 | Source-grounded explanations, learning guidance, formative feedback, RAG/LLM; запрет answer keys и подмены instructor review сохранён |
| F6 | Production security, HTTPS/proxy/private storage, persistent DB, backups/restore, SMTP/rate limits, env и инфраструктура |
| F7 | Deployment и публичный запуск; наличие production.py не подтверждает deployment |
| Отдельно | Impeccable sidecar synchronization; не часть A1.0 |

### A-roadmap и зависимости

A0 выполнен read-only. A1.0 — документационный baseline и checkpoint preparation.
A1.1 может выполняться **до** полной persistent runtime по отдельному разрешению.
После A1.6: minimal A3 protocol + minimal A8 source/ACL contracts → A2 → остальная A3 → A5 → A4 → expanded A8 → A6/A7 → A9 → A10.
Минимальные foundations — отдельные bounded contracts, не зависимость от всей A3/A8: [protocol](../architecture/LEARNING_PROTOCOL_V1.md). Цикла A2↔A3/A8 нет.

| A1 подэтап | Gate до начала | Acceptance |
|---|---|---|
| A1.0 baseline | Проверенный Git/F0/protected inventory | Docs + exact checkpoint, no source/data/API changes; review владельца |
| A1.1 adapter/feasibility | Явное разрешение synthetic live calls, model/account/terms и budget | Реальная выбранная моделью цепочка tools с correlation/results, разные цели, bounded errors/cost; mock недостаточен |
| A1.2 registry/loop | Acceptance A1.1, согласованный scope/schema и зависимости | Strict arguments, server capabilities, bounded loop, denied tools/ACL/cancel тесты; no official mutations |
| A1.3 runs/events | Schema/retention/migration approval | Owned/idempotent runs, ordered safe events, isolated migration и cross-account tests |
| A1.4 worker/recovery | A1.3, утверждённый DB pilot | Один worker, short claims/lease fencing, restart/cancel/unknown outcome tests, no network in transactions |
| A1.5 Activity UI | Стабильные authorized polling/events A1.3–4 | Реальные safe events, RU/KK/EN/themes/reduced motion, no secret/CoT, no stale sessions |
| A1.6 integrated agent | Предыдущие gates + разрешённый data-processing scope | Real model/tool/worker/UI acceptance, budgets/recovery/security, legacy Guide/LMS без регрессий |

| Этап | Область и приёмка |
|---|---|
| A2 | Student Course Architect: versioned personal plan, не official course; валидированные units/source references |
| A3 | Deterministic Learning Engine: typed renderer, sessions/formative attempts, reproducible grading; отдельно от official progress |
| A4 | AI Tutor / bounded adaptation; grounded permission-safe feedback, F5 требования сохранены |
| A5 | Basic interactive learning: explanation/example/check/feedback через approved templates |
| A6 | Practical software mode: версия ПО/источники, осторожный feedback; vision только после отдельного approval |
| A7 | Instructor Course Architect: reviewed drafts, explicit apply через existing Studio; no autopublish |
| A8 | Expanded RAG/knowledge management: provenance/ACL/versioning; semantic только после evaluation |
| A9 | Event-triggered scenarios: idempotent scoped triggers и limits, не самовольные mutations |
| A10 | Integrated QA/release readiness: browser/security/cost/recovery и F release gates |

Никакая строка roadmap не разрешает migrations, зависимости, paid calls, реальные uploads,
публикацию, certificate issuance или deployment. [A1.1 proposal](../architecture/A1_1_FEASIBILITY_PLAN.md), [checkpoint](../architecture/A1_0_CHECKPOINT_PLAN.md).

## Исторические планы и результаты (сохранены)


## F0 — targeted UX, завершено для owner review (2026-12-10)

- F0.1: существующий catalog search сохранён и проверен на одном/нескольких synthetic публичных курсах, RU/KK/EN, empty/reset/keyboard/mobile. Изменение/скрытие фильтра сложности **отменено**: название, metadata и logic остаются прежними.
- F0.2: Forgot/Reset реализован и проверен только с изолированным locmem mailer. Live SMTP **NOT VERIFIED / BLOCKED**; до публичного использования нужны trusted frontend origin, sender/SMTP/TLS, подтверждение доставки, общий production rate limit и решение по best-effort process-local queue. Сертификаты/production settings не менялись.
- F0.3: locked lessons → guest safe login/return, authenticated access panel, pending status, enrolled lesson. F0.4: frontend655/Django91PASS; real isolated Firefox300layouts + documented interactions/focus/Back/reduced-motion PASS. Отчёт `docs/ux/F0_VICE_RECTOR_FEEDBACK.md`.
- Следующий шаг — review владельца, **не автоматический F1**. Требование второго публичного курса сохраняется: **F1** — отдельный Course10 content/readiness audit; **F4** — только явно разрешённая публикация и проверка каталога с двумя настоящими курсами. Course10 пока неопубликован; placeholder/duplicate курс не создаётся. Полный F1–F7 план ниже сохранён.

## D7.2b — выполнено, ожидается review (2026-12-02)

Scoped course/curriculum/section/file UX завершён без изменения API/guards. Frontend564PASS, focused151PASS; настоящий изолированный Firefox:144 editor layouts и13 final interaction checksPASS. Shared-footer390RU/root200 overflow остаётся отдельно; original before evidence утрачен вместе с /tmp, after и помеченная реконструкция сохранены. См. docs/instructor-studio/d7-2b-course-curriculum-ux.md. D7.3 quiz/assignment authoring/review, D7.4 publication и D7.5 integrated acceptance требуют отдельных задач; не начаты.

## D7.1 — выполнено, ожидается owner review (2026-12-02)

D6.1–D6.6 и D7.2a сохранены незакоммиченными. D7.1 Dashboard: реальные очереди действий, компактная сводка и course rows; frontend555PASS, synthetic Firefox159checksPASS. См. docs/instructor-studio/d7-1-dashboard-ux.md. Следующие D7.2b–D7.5 не начаты; полная авторизованная интеграционная проверка и визуальная приёмка отдельно. Публикация/сертификаты/deployment не разрешены этим этапом.

## Актуальный план D3.2–F7 (решение владельца,2026-11-25)

Цель — публичный AI Courses v1.0 с двумя завершёнными курсами и встроенным AI Tutor. Новые курсы отложены до первого запуска. Это план, не разрешение автоматически выполнять последующие стадии. Course10 остаётся черновиком до отдельного решения владельца.

| Этап | Содержание / граница |
|---|---|
| D3.2 | Завершить текущую UX/UI и motion реализацию и проверку; личная визуальная приёмка владельца |
| D3.3 | Реализованы A/B/C/D материалы, выборочная оригинальная edge refraction Chromium и Firefox frost fallback; browser/tests завершены. Ожидается личная визуальная приёмка владельца; см. D33_LIQUID_GLASS_MATERIALS.md |
| D4 | Владелец принял; сохранён в `88a9b85` — `feat: finalize liquid reveal theme transitions`. Поведение и материалы сохранены в D5 |
| D5 | Реализованы горизонтальная витрина, открытый hero курса, отдельная панель доступа и единая программа. Проверка и доказательства: `docs/design/D5_CATALOG_COURSE_REDESIGN.md`. Ожидается визуальная приёмка владельца; D6 не начат |
| D6 | Учебное пространство и профиль |
| D7 | Оставшиеся Studio-specific уточнения и итоговая проверка; общая оболочка уже внедрена D3.2 |
| D8 | Полная проверка дизайна, accessibility, performance и regressions |
| F1 | Финализировать представление, описание и метаданные Course10 |
| F2 | Настроить и проверить выдачу сертификатов по отдельному решению владельца |
| F3 | Подготовить финальную Git-версию и план интеграции |
| F4 | Явное одобрение владельца и публикация Course10 |
| F5 | Встроенный AI Tutor: RAG + LLM API, объяснения в контексте курса, learning guidance, source-grounded ответы и formative feedback; не раскрывает ключи оценивания и не заменяет официальную проверку преподавателя |
| F6 | Production infrastructure: persistent DB, protected media storage, security, backups, environment variables и deployment configuration |
| F7 | Deploy и публичный запуск с HTTPS |

Для F6 сначала оценить подходящие free tiers: лимиты, условия институционального использования, стоимость хранения/трафика, безопасность и надёжность. Провайдеры пока не выбраны. D3.2 не реализует D3.3/D4 или F1–F7; никаких публикаций и включения сертификатов в этом этапе.

## Design roadmap — D3.1 complete, owner visual review required (2026-11-25)

- D3 was implemented but not visually approved. D3.1 refines it to owner-directed Obsidian/Frost/Aqua with Liquid Glass, continuous ASCII, independent restrained parallax, auth/footer and Studio overview improvements.
- Evidence: docs/design/D31_LIQUID_GLASS_REFINEMENT.md. Next action is owner review at isolated preview5199, then separate D4 authorization. Preserve D0–D8; no automatic publication or certificate activation.

## Design roadmap — D3 complete, owner review next (2026-11-25)

- D3 changes composition, not just palette: open asymmetric hero, one original scroll-linked ASCII sculpture, unboxed learning sequence, preserved real catalog and clear close. D3_LANDING_REDESIGN.md contains before/after monochrome evidence, Chromium matrix and limitations.
- Await owner visual review of D3. D4 theme transitions remain separate; D5–D8 not started. No course publication or certificate activation authorized.

## Design roadmap — D2 complete (2026-11-24)

- D2 shared Graphite/Lime semantic tokens, accessible states, local multilingual font delivery, specimen and DESIGN.md completed. Evidence: docs/design/D2_DESIGN_SYSTEM.md. Existing page composition/feature behavior preserved.
- Next separately authorized D3: homepage and one original ASCII Scroll. D4 theme transitions, D5 catalog/course, D6 learning/Profile, D7 Studio, D8 final isolated regression remain pending. Old D1/D0 notes below are historical. No automatic publication/certificate activation.

## Design roadmap — D1 complete (2026-11-24)

- D0 checkpoint888317e on design/graphite-lime; D1 actual-browser visual audit complete with no UI edits. Current redesign sequence D0–D8 lives in docs/design/REDESIGN_ROADMAP.md; evidence and limits in D1_VISUAL_AUDIT.md.
- Next separate task D2: semantic Graphite/Lime system, multi-script font delivery, component states, both themes. D3: one original ASCII Scroll; D4: safe theme transitions; D5catalog/course; D6learning/profile; D7Studio; D8isolatedfinalverification.
- Existing auth/access/media/assessment/business rules remain fixed. Content/publication/certificate decisions from C5 are independent; no automatic publication or issuance in redesign.

## Current priorities — C5 (2026-11-24)

- C1–C4 and Lesson115/Module6 implementation are complete; older production priorities below are historical snapshots, not current blockers. C4 full isolated student workflow passed; C5 fixed neutral reviews404 and checked publication readiness.
- Next: owner reviews sources/assessment and course-wide description, then separately authorizes Studio acknowledgement/request and administrator decision. Course10 remains unpublished; no requests submitted. See docs/courses/course10-publication-c5.md.
- Certificates remain disabled: obtain issuer/global/policy/public-verification decisions, rehearse issuance on a fresh isolated copy, then separately authorize configuration and precise116notice update. Publishing course does not require enabling certificates.

**Status snapshot:** 2026-11-09 (updated after Lesson 115 V1 technical QA). Derived from the latest audit reports, current git state and user-approved roadmap. Recheck before starting work.

## Completed or present

- Cinematic frontend redesign Phases 1–3 are in commits `42455ca` and `e1ae750`; preserve these changes.
- Protected instructional video infrastructure is in commit `28ff315`.
- Course 10 Module 5 text curriculum/import work exists in commit `ca684c3` and has uncommitted manifest/importer edits. The database audit snapshot recorded Course 10 modules 1–5 and lessons 100–111, 113–115; course remained unpublished.
- Lessons 113 and 114 had three integrated videos each; Lesson 114 also had two VTT files. The audit found matching stored attachment hashes. Browser verification of authenticated Lesson 114 remains unverified.
- Modules 1–4 content/asset state is documented in the audits. Do not change it as part of remaining Lesson 115 work.
- Lesson 115 V1 has a full-quality local technical master, aligned VTT and QA report. It is not author-approved or attached. V2/V3 have not been preview-rendered; see `video-production/lesson-115-production/V1_PRODUCTION_QA.md`.
- Project audit phases 1–4 have reports under `docs/project-audit/`.

## Active priorities

1. **Finish Lesson 115 production and review.** First obtain human listening and author review of the V1 technical candidate. If approved, render V2 and V3 previews with the same Remotion pipeline and no continuous music, inspect each, then render full-quality versions only after their QA passes. The compositions are explanatory illustrations, not CapCut screen recordings; keep that distinction visible. Use a separately authorized media integration task after review. No Lesson 115 attachment records were found in the dated audit snapshot, which must be refreshed before any import. Keep Course 10 unpublished.
2. **Define Module 6 with the content owner.** No database module, JSON, source, number of lessons, objectives, rubric, quiz/assignment configuration, retake policy or certificate evidence was found. The audit says graded assessments belong in Module 6 but does not specify them. Obtain decisions; do not invent content or thresholds.
3. **Run course-wide remediation after author/content approval.** Candidate items from the audits: update Course 10 description before publication; correct stale Module 3 asset-manifest status; reconcile Course 8 Lesson 92 canonical JSON with approved database content; preserve unknown Course 1/9 data pending owner confirmation; add safeguards around demo seeding; label historical docs.
4. **Authenticated Lesson 114 browser verification.** Prior reports lack an authorized read-only test session. Arrange an isolated test session/environment without changing real accounts or learner data; verify video playback, seeking, captions, permissions and responsive UI.

## Technical remediation queue

- **Before any deployment:** verify actual production settings/topology. The local `check --deploy` failure/warnings in Audit 04 are conditional and do not prove production settings are the same.
- **Performance:** measure query counts for Studio course/dashboard/submission views; Audit 04 found source-level query growth, not measured production slowdown.
- **Maintenance:** define retention for expired/revoked `LessonPlaybackGrant` records, then implement a bounded cleanup only after data-retention approval.
- **Test reliability:** finish/run the full Django suite with a known isolated DB; optionally split local large-media integration tests while retaining explicit verification.
- **Release QA:** browser-test public and authorized role flows, locales/themes, responsive layouts, reduced motion and protected media on the actual deployment topology.

## Release gates

- Keep Course 10 unpublished until explicitly approved.
- Do not create/issue Course 10 certificates without approved policy and evidence criteria.
- Do not attach planned video records before real files, captions and provenance pass validation.
- Preserve Course 8 and all learner progress; don't run broad seed/import commands without reviewing their effects.
- No publication, migration, import, commit or push is authorized by this roadmap.

Evidence: `docs/project-audit/02-course-content-and-database-audit.md`, `03-media-and-production-audit.md`, `04-technical-quality-and-bug-audit.md`.

## D7.3 — результат 2026-12-03

Assessment draft safety и submission review UX реализованы и проверены на изолированном API/Firefox; ожидают ручной приёмки владельцем. D7.4/D7.5 не начаты. Отдельный известный shared-shell пункт: footer reflow при 390px/RU/200% root text; не скрывать overflow. Отчёт: docs/instructor-studio/d7-3-assessment-review-ux.md.

## D7.4 — результат 2026-12-03

Publication readiness/contextual navigation/request/admin states проверены на изолированном Django и Firefox; ожидается ручная приёмка. Следующее предлагаемое D7.5: один полный изолированный Studio regression с сохранением D7.2/D7.3 draft safety и публикацией только синтетического курса. Shared-footer390RU/root200 остаётся отдельным согласуемым QA-пунктом. D7.5/D8/F не начаты. Отчёт docs/instructor-studio/d7-4-publication-readiness-permissions.md.
