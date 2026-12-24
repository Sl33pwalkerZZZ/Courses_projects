# Current Project State

## 2026-12-24 — Генератор подключён к основному сайту для персонала

- Разрешено владельцем: копия рабочей базы, новые таблицы, правка `config/settings.py`, доступ администраторам и преподавателям.
- Рабочая база: добавлены 15 таблиц `agent_core`/`learning`. 37 прежних таблиц совпали с копией побайтно, 3 служебные
  таблицы Django пополнились. Копия: `.local-course-backups/db-before-generator-20261224-114926.sqlite3`.
- Генератор выключен, пока владелец не выполнит `manage.py generator authorize`. Платных запросов не было.
- Проверено на копии базы с MOCK: путь от темы до импорта в Studio, 404 для ученика и гостя, интерфейс трёх ролей.
- Тесты: 864, падения те же, что на `90d91bd` (94 ошибки и 3 провала на Windows); frontend 656/19, как раньше.
- Не проверено: LIVE на основном сайте, запуск `run.sh` на Linux.

## 2026-12-24 — Реальные ИИ-инструменты и наглядность в занятиях

- `find_ai_tools(subject, tasks)`: сервисы из `learning/toolbox.json` (новый сервис — одна строка) и живой поиск GitHub
  (MCP-серверы и скиллы: от 300 звёзд, обновлялись за полгода, без «заработай $»). Документация сервисов входит в индекс.
- Новые блоки: `diagram` (этапы), `image`, `video`. Модель выбирает только ID, адрес, лицензию и автора ставит сервер.
- Картинки только с открытой лицензией: README проектов GitHub, руководство Blender, Wikimedia Commons. Документация Unity
  и Unreal закрыта, её скриншоты не берём. Браузер ученика грузит картинки напрямую с этих сайтов.
- Видео: YouTube Data API, нужен `YOUTUBE_API_KEY`. Отсев: отметка об оплаченной рекламе, слова о спонсорах, промокодах
  и erid, «топ-10», трейлеры, короткие, старые и малопросматриваемые ролики. Скрытую рекламу фильтр не распознаёт.
- В Studio картинки и видео переносятся ссылками. Лимиты: программа 12 шагов, занятие 14; `MAX_EVENTS` 160.
- LIVE на GPT-5.4 с новыми инструментами и поиск видео с настоящим ключом не проверялись.

## 2026-12-24 — Модель генерации GPT-5.4 и занятия под ситуацию ученика

- Программы и занятия пишет `gpt-5.4` (OpenAI, $2.5/$15 за 1 млн токенов) вместо `gpt-4.1-mini`; чаты остались на Groq.
  Chat Completions принимает для неё инструменты только с `reasoning_effort: none`; рассуждения потребуют Responses API.
- Занятие: до 8000 токенов ответа, контекст 90 КБ, 10 минут на запуск. Для Groq действуют прежние пределы.
- `get_unit_brief` передаёт `notes`: раньше автор занятия не видел, что ученик написал о своей ситуации.
  Промпты требуют строить программу вокруг проекта ученика и не делать обзорных занятий.
- Проверено тестами без сети к модели; LIVE на GPT-5.4 ещё не запускался, качество не оценено.

## 2026-12-24 — iteration_limit и предложение создать курс

Занятие падало с `iteration_limit`: модель повторяла один отклонённый черновик, а ответ `duplicate_call` не называл ошибок.
Теперь повтор возвращает список замечаний, безвредные лишние поля блоков убираются до проверки (`protocol.tidy`), причины
отказа пишутся в `service-worker.log` без текста занятия. Журнал показал вторую причину: источник английский, и модель
пересказывала цитату по-русски. Теперь цитата берётся из текста занятия, почти точная заменяется настоящим предложением,
а неподтверждённый вопрос убирается, если остался хотя бы один подтверждённый. LIVE: занятие «Введение в Unity AI» подготовлено 24.12.2026 после двух отказов.
Если поиск в каталоге ничего не нашёл, `CatalogState` предлагает создать личную программу; запрос передаётся в форму `/learn`.

## 2026-12-24 — Свой поиск по документации вместо Tavily

`learning/search.py` хранит локальный индекс каталогов (SQLite FTS5): Python, Blender, MDN, Unity 6000.7, руководства
Unreal Engine, Roblox — около 25 тысяч страниц. Другие темы идут в MediaWiki API. По умолчанию
`LEARNING_SEARCH_PROVIDER=docs`; `tavily` остаётся переключателем. Индекс строит `./run.sh mvp index` или запуск LIVE.
Проверены реальные запросы и чтение страниц; с платной моделью не проверялось. Документация английская: русский запрос
без совпадений один раз возвращается агенту с просьбой перевести. Добавлены домены docs.unity.com, dev.epicgames.com,
create.roblox.com. `robots.txt` Blender разрешает поиск, но закрывает сайт для ряда ИИ-агентов: до публичного запуска
владельцу решить, передавать ли модели текст его страниц.

## 2026-12-23 — Исправление занятия после отказа проверки

При подготовке занятия в личной программе и в курсе преподавателя генератор отводит
последние два шага на отправку урока и возможное исправление. Если проверка отклоняет
формат, качество урока или подтверждение ответа, следующий запрос требует исправленную
версию. Лимиты запросов и проверка ответов сохранены. Повтор из карточки проверен на
отдельной тестовой базе с имитацией ответов модели.

## 2026-12-23 — Повтор запроса при обрыве связи с Groq

При подготовке занятия личной программы или преподавательского курса worker может
один раз повторить текущий запрос модели после временного обрыва соединения.
Обе попытки учитываются в бюджете. Резерв первой попытки сохраняется, если её
стоимость неизвестна. Уже завершённое с ошибкой занятие можно повторить из карточки.

## 2026-12-23 — Тестирование Tavily в генераторе курса

Изолированный MVP поддерживает `MVP_COURSE_TEST_NO_QUOTAS=1` для временного снятия
почасовой квоты и ограничения поисков Tavily на этапе планирования и генерации занятий
преподавателя. LIVE с разрешённым веб-поиском проверяет наличие ключа при старте.
Настройка аккаунта и команды запуска описаны в [README](../../README.md).

## 2026-12-23 — Course Generator MVP: реализован, принят на MOCK, LIVE проверен на малой выборке

Работают оба сценария: личная программа студента и черновик курса преподавателя с переносом в Studio как
неопубликованного курса. Новое приложение `learning`, расширен `agent_core`; всё включается только через
отдельный запуск `./run.sh mvp`, обычный `config.settings` не изменён и отвечает 404 на новые адреса.
Модуль обучения 74/74; frontend 675 PASS, 2 SKIP; новых падений backend нет; чистый clone и браузер проверены.
LIVE (`gpt-oss-120b`, Groq): программа, занятие, Tutor, курс из 2 занятий и перенос в Studio — PASS; 53 из 60
разрешённых запросов, $0.0425. A1 ledger не изменён. Рабочая SQLite, медиа, `.env` и настройки совпадают с исходными хешами.
Локальный коммит в `design/d6-learning-profile`, push не выполнялся. Не проверены: курс из 10 занятий на модели, веб-поиск (отложен владельцем).
Подробно: [журнал исполнения](../architecture/COURSE_GENERATOR_MVP_EXECUTION.md).

## 2026-12-22 — A1 source checkpoint и clone reproducibility

Owner разрешил commits/push текущей ветки; A1 source/fixtures и воспроизводимый
MOCK launcher подготовлены отдельно от mutable ledger/traces/media/settings.
Свежий чистый snapshot: frontend666PASS, backend295run/294PASS/1SKIP, launcher4PASS,
focused78PASS, lint/build/check/migration consistencyPASS. Реальный HTTP MOCK:
JWT/Viteproxy/worker/Tutor13events/otherowner404; без новых live, без нового browser
acceptance. SQLite/settings/ledger hashes unchanged; Course10draft/сертификатыOFF.
`npm audit`6findings incl1critical: production blocker, не исправлены автообновлением.
Старое временное owner-demo окружение недоступно после перерыва; новый launcher
проверен из clone snapshot с отдельными SQLite/media, не выдан за прежний live proof.
Точный scope/команды/исключения/branch review: [checkpoint](../architecture/A1_CHECKPOINT_RELEASE.md).
Следующее — owner решение о PR/master и отдельные F/A gates, не автоматический A2/deploy.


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

## A1 FULL — checkpoint PASS, A1.1 live gate BLOCKED (2026-12-21)

- Ровно три owner-authorized local commits: `6cff50d` (A21 F0 source/tests), `f6bc56d` (B1 report), `01579c0` (C12 architecture/memory), 34 уникальных reviewed blobs. HEAD теперь `01579c0d0c7562886775df820ae5b4a4d6e9956c`, та же `design/d6-learning-profile`; no push/других commits.
- Создан `agent_core` с provider-neutral contracts, bounded Groq HTTP adapter, тремя synthetic proof tools, budget reservation prototype и offline tests. Existing AI Guide/URLs/settings/frontend не изменены. Это partial A1.1, не готовый Agent Core.
- Live gate BLOCKED: raw UTF-8 bytes+2048 не доказывает provider tool/chat framing bound; эвристика удалена. Единственная использованная документированная ceiling131072 превышает approved cumulative input12000, поэтому default budget останавливает запрос до transport. Live calls0/tools0/tokens0/costUSD0. Socket timeout не гарантирует hard total deadline; late final answer отклоняется, slow-drip containment и caller file lock остаются до live.
- A1.2–A1.6 NOT STARTED: нет agent profiles/LMS tools/models/migrations/API/worker/UI/browser evidence. Mandatory live proof не заменён mocks. Durably resume: [A1 ledger](../architecture/A1_EXECUTION_STATUS.md), [provider findings](../architecture/A1_PROVIDER_FEASIBILITY.md).
- Тесты выполнялись только в verified isolated settings/media и SQLite test memory, без real records. Финальные команды/counts и сохранность фиксируются в ledger; исторические F0 tests отдельно. F1 interrupted/SMTP unresolved; Course10 draft/certificate policy disabled; F2–F7 и sidecar sync сохранены.


## A1.0 — архитектурный baseline и checkpoint preparation (2026-12-21)

- A0 read-only audit принят владельцем. A1.0 документирует утверждённые modular monolith, shared Python Core для Architect/Tutor, personal paths, deterministic Learning Engine, typed React protocol, single DB worker/polling и ACL-aware lexical retrieval. Agent Core/tools/worker/migrations **не реализованы**.
- Старт подтверждён: `design/d6-learning-profile`, HEAD `5eaa04bafcbb2bf6aa32b84eb3310f9a0838a65b`, 16 modified tracked, 91 grouped untracked entries, пустой индекс. Это matches A0; F0 source unchanged. D6–D8 commits `0ac92a9` / `5eaa04b` уже существуют.
- F0 ещё uncommitted. F1 **прерван**, полного final report нет; прежние `/tmp/ai-f0-20261210-qtsy4z1t/` и `/tmp/ai-f1-20261210-n19de94_/` при recovery отсутствовали. Наличие прежних test results не выдаётся за новый запуск. F1/F2/deployment/SMTP не завершены этим этапом.
- Подтверждён existing Groq AI Guide и `config/production.py`; старое отрицание runtime/provider/production module исправлено в living memory, исторические аудиты сохранены. Production source не доказывает реально развернутый сервис.
- [Baseline](../architecture/A0_AI_COURSES_2_ARCHITECTURE.md), [Core](../architecture/AGENT_CORE.md), [protocol](../architecture/LEARNING_PROTOCOL_V1.md), [threat model](../architecture/AI_THREAT_MODEL.md), [checkpoint](../architecture/A1_0_CHECKPOINT_PLAN.md), [A1.1 proposal](../architecture/A1_1_FEASIBILITY_PLAN.md).
- Source checkpoint F0: 21 файл (13 modified +8 new); F0 report отдельно; safe synthetic evidence optional. CURRENT_STATE/ROADMAP содержат и прежний F0, и новый A1.0: отнесены к architecture docs commit без потери F0 текста. Независимый native `security_reviewer` подтвердил scope; его review не является новым E2E.
- SQLite integrity ok / FK0; Course8 published, Course10 unpublished, Course10 policy enabled/issuer_approved false (read-only). Ни staging/commit/push/branch switch, ни model calls/install/deployment не выполнялись. Protected source/settings/DB/media сохранены; финальная сверка — в checkpoint report.
- Следующий шаг: owner review документации и отдельных F0/docs checkpoint proposals; затем отдельное approval A1.1 synthetic live proof с bounded budget. F-фаза и Impeccable sidecar sync остаются отдельными задачами.


## F0 — точечные UX-исправления, ожидается owner review (2026-12-10)

- Продолжена `design/d6-learning-profile`, HEAD `5eaa04b`; локальные checkpoint `0ac92a9` (73 source/test) и `5eaa04b` (20 docs) сохранены. В начале индекс пуст, только local settings tracked +82 untracked entries. Нет staging/commit/push/merge или переключения ветки.
- F0.1: существующий поиск подтверждён с одним/несколькими synthetic public courses; CatalogFilters, difficulty labels/metadata/logic и catalog implementation не менялись. F0.3: guest locked row → safe course-return login; authenticated/pending → focusable existing access panel; enrolled → прежний lesson link. Backend access остаётся окончательным.
- F0.2: локализованные Forgot/Reset, анонимные API без JWT/refresh/retry, bounded async delivery без account lookup/SMTP wait в HTTP request, Django token TTL≤1h, validators/CAS, HMAC cache rate limits, private/no-store, trusted explicit origin, fragment removal, duplicate/session/unmount safeguards. Найденные Firefox focus defects исправлены и проверены. Очередь best-effort/process-local; production требует общего limiter и решения по delivery durability. Уже выданные JWT не отзываются новой recovery-функцией.
- Real isolated Django8290/Vite5290 + установленный Firefox:26 critical assertions,6 multiple-search,300 layout states,2safe-return/Back,4reduced-motion assertions PASS. RU/KK/EN, обе темы,1440/1024/768/390/320,root100/200; это не новый native-zoom/AT audit. UI recovery/login/application/lesson; admin approval и дополнительные access probes — real API. Только synthetic DB/storage/accounts, locmem email. Итоговые browser traces без pageJSerrors/внешних origins.
- Focused143/full655 frontend PASS, isolated Django91PASS; lint0warnings, buildPASS с прежним >500kB warning (main510.36kB), check0issues, whitespacePASS. Независимые native frontend/security read-only reviews выполнены; первоначальный SMTP timing blocker устранён. Production SMTP **NOT VERIFIED / BLOCKED**: working settings не менялись, live email не отправлялся; console/file/custom backends fail closed.
- Полный отчёт: `docs/ux/F0_VICE_RECTOR_FEEDBACK.md`, безопасные synthetic evidence: `docs/ux/evidence/f0/`. Рабочая SQLite/settings совпадают по SHA-256; integrity/FK PASS,Course8published/Course10unpublished. Исходные11700 файлов и прежние untracked материалы сохранены. F1–F7 не начаты; второй публичный курс — отдельные F1/F4. Impeccable drift/sidecar-sync остаётся отдельной задачей, без doctor/repair.

## D8.5 — итоговая интеграционная QA, owner review pending (2026-12-09)

- Ветка design/d6-learning-profile, HEAD ab28f5f; D6–D8 WIP сохранены, без staging/commit/push. Только одна новая UI правка: компактная quiz position label на отдельной wrapping строке. Actual320/EN/light/root200 overflow321→308/client308; один structural/SSR regression. Независимый frontend reviewer одобрил scope.
- Свежая synthetic SQLite/private/public, реальные Django8285/Vite5285 и compiled preview5385, email locmem, внешний AI provider mock без real key. Working DB не копировалась. UI registration→approval→media→quiz10/15FAIL,11/15PASS→project reject/revision/approve92→explicit completion100%→relogin PASS.39dirty-guard assertions для пяти редакторов;14publication checks. Только synthetic course опубликован.
- Firefox324layout states PASS; все6widths/обеthemes/root100/200, языки по описанной не-Cartesian матрице. Actual media decode/VTT/206/SPA grant cleanup;9extra checks включая initialProfile failures и pause/resume. Clean production9auth/route checks и отдельная compiled324-layout matrix с exit0,0JSerrors. Единичный dev Login import error в rapid automated navigation отдельно зафиксирован, cause не доказана, production не воспроизвёл. Chromium/realAT BLOCKED; D8.3 native zoom evidence переиспользовано, не новый прогон.
- Focused359/full615frontend PASS; lint0errors/0warnings, buildPASS с прежним503.64kB warning. Isolated Django365PASS/1SKIP/0FAIL; file-backed streaming32PASS(overlapping subset); check0issues.24actualHTTP security checks PASS. Missing explicit private/no-store ряда personal APIs — отдельный F6gap, не доказанный cache leak.
- Отчёт и explicit checkpoint manifest: docs/design/D8_5_FINAL_REGRESSION.md; synthetic evidence: docs/design/screenshots/d85/. Working SQLite/settings hashes совпадают со стартом; Course8published,Course10unpublished. Все7собственных QA-портов закрыты; local artifacts сохранены. D-фаза готова к owner review с documented browser/AT/performance ограничениями; F1–F7 не начаты.


## D8.4 — измеренная Canvas оптимизация (2026-12-08)

- design/d6-learning-profile, HEAD ab28f5f, существующие D6–D8.3 сохранены, без staging/commit/push. Impeccable/независимые readonly frontend+security reviews выполнены.
- Единственная production optimization: checked ASCII row batching с компенсацией реального glyph advance, font/cell cache +fonts.ready invalidation и исходным per-glyph fallback. Actual Firefox6 frozen-frame RGBA comparisons:0 differences; median Canvas microbench desktop3.225→1.250ms, compact2.375→.700ms. Это не GPU frame time/sustainedFPS.
- Lazy всего каталога испытан и отклонён: малая direct-route экономия не оправдала дополнительную ступень hero. App восстановлен byte-exact к pre-D8.4; авторизация/session keys/границы не менялись. Main503.64kB warning остаётся; manualChunks/лимит warnings/dependencies не менялись.
- Production baseline60cold/warm samples/10routes, checked-auth interleaved A/B30samples/3routes. Reused-session public final samples признаны несопоставимыми, не выданы за ускорение; общая loading/FPS победа не заявляется. LongTask/CLS/INP/fieldCWV недоступны/не измерены.
- Реальный isolated Firefox+Django:80layout cases/11 interaction assertionsPASS, настоящий JS failure/loading/retry, theme/media/captions/cleanup, AI text/focus, dirty Stay/Discard, student Studio denial. Reduced320 staticASCII/liquid и actual hidden pause/resumePASS. Screenshots+JSON:docs/design/screenshots/d84/.
- Final focused138PASS, full614PASS; lint0errors/0warnings (4старых warnings очищены без suppressions); normal buildPASS с503.64kB warning; isolated Django check0issues, diffcheckPASS. Backend suite не запускалась: backend не менялся.
- Отчёт docs/design/D8_4_PERFORMANCE.md. Рабочая SQLite/settings и course publication не менялись. D8.5/F не начаты; требуется owner review.


## D8.3 — доступность и native Firefox zoom (2026-12-08)

- Ветка design/d6-learning-profile, HEAD ab28f5f; прежние D6/D7/D8 changes сохранены, без staging/commit/push. Единственная UI правка: light muted #435B6D→#3B5365, реальный hero contrast4.462→5.051min по измеренным dynamic samples. DESIGN и3 regression tests согласованы.
- Настоящий isolated Firefox143+Django/Vite:216 geometry states без horizontal overflow; native fullZoom200/400% даёт effective720/360/320 CSSpx при root16px, DPR2/4. Это не root font scaling.28 DOM states/676 visible text samples,9 keyboard +6 validation/guard/theme assertions; reduced AI320/Escape PASS. Native media play/seek/captions проверены отдельно browser API, не выдаются за ручное управление.
- Focused84PASS; full608PASS; lint0errors/4existing warnings; buildPASS с existing503.09kB chunk warning; isolated Django check0issues, diffcheckPASS. Backend suite не запускалась (backend не менялся). Independent native frontend/security readonly reviews выполнены.
- Chromium отсутствует; MCP ожидает отсутствующий Firefox1578. Orca установлен, но DISPLAY недоступен: screen-reader verification не выполнена. Полное WCAG conformance и sustainedFPS не заявляются. Firefox chrome CSP diagnostics и прежняя intermittent font uncertainty не объявляются исправленными.
- Отчёт docs/design/D8_3_ACCESSIBILITY_QA.md, evidence docs/design/screenshots/d83/. D8.4/D8.5/RAG не начаты; требуется owner review.



## D8.2 — purposeful microinteractions (2026-12-07)

- design/d6-learning-profile, HEAD ab28f5f; накопленные D6–D8.1 сохранены, без staging/commit/push. Реализован именно owner-defined D8.2 motion; старая таблица D8.0 была предложением, D8.3 автоматически не начинается.
- Shared SaveStatus для course/lesson/quiz/assignment: neutral clean, saving/error/dirty/saved по существующему acknowledged state; новый dirty выше старого success, дублирующие success Notice убраны. Hooks/guards/payload не менялись; detailed error alert остаётся единственным error announcement.
- AI Guide finite180ms entrance, immediate focus-restoring close; confirmed-only lesson check/live text вместо частиц; existing Notice finite120ms opacity. Только no-preference, без loops/deps/blur. Дополнительный320RU/root200 expanded AI warning overflow исправлен локальным wrap после Text Range диагностики.
- Real isolated Django8282/Vite5282/Firefox:10 interaction assertions и216 geometries PASS; real saves/fail/retry/newer edits, AI history (external provider stub only), failed/confirmed completion/reload. Отдельный reduced profile подтвердил static save/Notice/check/AI. Controlled timeline PNG+bounded RAF не являются FPS benchmark.
- Initial focused95PASS, final focused196PASS, final full frontend605PASS; lint0errors/4existing warnings, buildPASS с503.09kB chunk warning; isolated Django check0issues, whitespacePASS. Source reviewer и fresh evidence frontend_reviewer без supported blockers в своих пределах; native impeccable_motion_reviewer unavailable, стандартный capture требует отсутствующий Chromium. Полный AT/native zoom/sustainedFPS не заявляются.
- Console: одна local-font download ошибка в full browser run, причина не установлена;3 последующие реальные font load/fetch/reload проверки200 безconsoleerrors. Не выдается за исправленную проблему.
- Отчёт docs/design/D8_2_MICROINTERACTIONS.md, evidence docs/design/screenshots/d82/. Ожидается review владельца; D8.3–D8.5/RAG не начаты.


## D8.1 — responsive reflow / upload accessibility (2026-12-07)

- Продолжена design/d6-learning-profile, HEAD ab28f5f, без staging/commit/push. Сохранены D6/D7/D8.0, локальные settings, рабочие данные и untracked материалы.
- Реальные BEFORE: home390RUdark/root200 scroll459,320RUlight/root200455; footer390404. Минимальные minmax/min-width/wrap fixes и footer line-height1.5 дают378/308 без clipping/font reduction. Desktop42ch copy сохранён; Obsidian/Frost/Aqua и motion не менялись.
- Student file rules/error связаны через stable IDs; shared Studio Input объединяет descriptions, attachment/image/DOCX получили RU/KK/EN инструкции по существующим validators. API/лимиты/lifecycle/guards/auth не менялись.
- Новый isolated Django8281/Vite5281 +настоящий Firefox:432/432 layout cases на6 экранах ×6 widths ×3 locales ×2 themes ×2 root text sizes;8 upload interaction assertions PASS, включая реальный synthetic503 и retention. Отдельный reduced-motion Firefox query/static ASCII/catalog anchor PASS. Screen reader/native zoom/Chromium/FPS не заявляются.
- Initial focused33PASS, broadened162PASS, full frontend597PASS; lint0errors/4pre-existing warnings, buildPASS с прежним >500kB warning; isolated Django check0issues, whitespacePASS. Native readonly frontend_reviewer: один42ch concern исправлен, других blockers нет.
- Отчёт docs/design/D8_1_REFLOW_ACCESSIBILITY.md; evidence docs/design/screenshots/d81/. D8.2–D8.5 не начаты, ожидается owner review.

## D7.1 visual hotfix — real Dashboard (2026-12-02)

- Продолжена design/d6-learning-profile, HEAD ab28f5f; D6/D7.2a/D7.1/D7.2b и settings/untracked сохранены. Без staging/commit/push.
- Actual Firefox + свежие изолированные Django8274/Vite5274 и SQLite/media /tmp/d71-hotfix, synthetic10courses/1published/9drafts: до исправления Dashboard strip имел computed padding0, label/value около1px от границ. Причина scoped D7.1 padding:0 поверх общих glass/command правил. Исправлены padding/gap/типографика и mobile rows, добавлен heading «Сводка курсов» RU/KK/EN; approved queues→summary→courses сохранён.
- Исходные studioDashboard.attention/noPending/statusHint полные во всех словарях; actual fresh app до исправления уже переводит их правильно. Владелецский localhost5173 недоступен, поэтому точная причина его прежних raw keys НЕ установлена; stale bundle только гипотеза. i18n/API не переписывались, JSX не содержит hardcoded RU fallback.
- Focused37PASS; actual-bootstrap SSR locale regressions3; full567PASS; lint/build/whitespacePASS. Сохранён opt-in mounted browser regression tests/browser/studio-dashboard-runtime.mjs. Настоящий Firefox60/60 Dashboard layouts/localizations PASS, keyboard visible focus; min label gap21px/value gap17px. Whole page58/60: known shared footer390RU/root200%404px остаётся отдельным замечанием. Native frontend_reviewer read-only без блокеров.
- Отчёт docs/instructor-studio/d7-1-visual-hotfix.md, actual before/after и JSON evidence/d71-hotfix/. Изолированные тестовые процессы остановлены; SQLite/settings сверены по hash, исходные файлы не удалялись. Для закрытия исторического raw-key инцидента нужен reload актуального владельческого runtime и проверка served modules, если симптом повторится. D7.3 не начат.

## D7.2b — editor UX проверен, ожидается owner review (2026-12-02)

- Сохранены design/d6-learning-profile, HEAD ab28f5f, все D6/D7.2a/D7.1 и local settings/untracked; без staging/commit/push. Scoped editor CSS: компактный context/tabs/metadata, selected lesson, плотные sections/file lists, truthful type/filename/empty и lesson saving/dirty status; RU/KK/EN. Save/guard/order/placement/backend contracts не менялись.
- Focused151PASS, frontend564PASS; lint/build/check/whitespacePASS. Native frontend_reviewer: read-only без блокеров; long reorder error проверен отдельно.
- Реальный Firefox +изолированный Django8273/Vite5273, fresh synthetic6modules/24lessons:144/144 editor layout PASS,13/13 финальных interaction assertionsPASS (503 retention, pending newer metadata, section create/reopen, video/VTT move и student preview track, keyboard, contextual retry). Отдельные native Stay/background-refresh наблюдения в начальном run задокументированы отдельно. Reduced-motion real query=true,320KKdark/root200 без overflow.
- Whole-page140/144: существующий shared footer при390RU/root200 расширяется до404px, воспроизводится без нового stylesheet; editor overflow0. Это открытая shared-shell/D8 задача, не скрыта clipping. Native zoom/screen reader/Chromium/performance не заявляются.
- Старый /tmp/d72b-qa исчез; минимальный стенд восстановлен, оригинальные before PNG утрачены. Новые evidence/d72b содержат actual after и явно помеченное style-only реконструированное сравнение. Рабочая SQLite/settings не направлялись в QA и сверены по hash продолжения; предыдущий полный snapshot недоступен.
- Отчёт docs/instructor-studio/d7-2b-course-curriculum-ux.md. Следующие D7.3–D7.5 не начаты; требуется review владельца.

## D7.1 — Dashboard UX refinement (2026-12-02)

- design/d6-learning-profile, HEAD ab28f5f; после laptop restart подтверждены28 modified/70 untracked, index пуст. D6 и D7.2a сохранены; release/master не затронуты, без staging/commit/push.
- Владелец подтвердил порядок: доступные очереди → сводка курсов → список. Pending submissions ведут в existing review queue; pending publications доступны как moderator action, для author только count/ожидание решения. Только реальные nonnegative integer counts; missing не становятся0. Enrollment count API не предоставляет, не добавлен.
- Компактные course rows с переносом длинного title, Curriculum/Edit/Publication ссылками и пояснением draft visibility vs request status. Independent metrics/projects loading/error/retry сохранены. Редакторы/guard D7.2a, API, роли, backend и certificate/publication semantics не менялись.
- Focused dashboard/shell/permissions/session80PASS; full frontend555PASS, lint/build и git diff --checkPASS. Native frontend_reviewer/security_reviewer выполнили read-only source review без блокеров, сами тесты/браузер не запускали.
- Системный Firefox143.0.3 +изолированный frontend-only fixture настоящих компонентов:144 layout cases (2roles×6widths1440/1024/900/768/390/320×2themes×3languages×normal/root200%) +15 states/retry/keyboard checks =159PASS; отдельный реальный reduced-motion query true,320KKdark200% без overflow/entrance animation. Это synthetic props/MemoryRouter, НЕ новый Django/authenticated E2E. Рабочая БД не использовалась. Before screenshots реконструированы из verified HEAD blobs без отката рабочих файлов, after сняты после стабилизации theme CSS.
- Отчёт docs/instructor-studio/d7-1-dashboard-ux.md, доказательства evidence/d71/. Working SQLite/settings SHA-256 неизменны;2139 baseline файлов сохранены, пропавших0. Все прежние untracked/D6/D7.2a сохранены. QA Vite/Firefox остановлены.
- Ожидается owner visual review. D7.2b/D7.3/D7.4/D7.5 не начаты. Ограничения: полный App/Django dashboard, screen reader/native zoom/Chromium/contrast/performance остаются отдельными проверками.

## D7.2a — metadata существующего draft защищены (2026-12-01)

- Продолжена design/d6-learning-profile, HEAD ab28f5f; release ref и все D6.1–D6.6 сохранены, без staging/commit/push.
- Реальный Firefox + изолированный Django воспроизвёл потерю metadata title при tab navigation до исправления. CourseForm существующего черновика теперь имеет нормализованный saved baseline, dirty/clean/saving status и переиспользует S2.1 router/beforeunload guard с RU/KK/EN confirmation. Default lesson guard не изменён; NewCourse/WordImport, quiz/assignment authoring не расширялись.
- PATCH подтверждает только submitted snapshot. Newer input, включая возврат к предыдущему baseline, сохраняется; pending тоже требует подтверждения ухода. Доступные поля при pending, disabled submit/aria-busy, существующий synchronous action lock/abort/auth isolation сохранены. Ошибки не очищают draft; same-course refresh не переинициализирует его.
- Финальные Studio/navigation/session130PASS, полный frontend543PASS; lint/build и git diff --checkPASS. Нативный frontend_reviewer выполнил read-only review с повторной проверкой pending delta, без блокеров; сам тесты/браузер не запускал.
- Настоящий React +Django8272/Vite5272 +Firefox143.0.3, отдельные /tmp/d72a-qa SQLite/media/settings:24 assertionsPASS. Stay/Discard, Back, failed503, delayed save/newer input, pending Stay, duplicate submit одинPATCH, reopen, RU/KK/EN/native confirm/focus,390pxlight/dark. beforeunload проверен через cancelable event; полноценный hard reload/close и keyboard-only путь не заявляются. Ошибки ожидания lazy routes в QA script исправлены без изменения router.
- Working SQLite/settings SHA-256 неизменны;2132 baseline файлов сохранены, пропавших0. Course8/Course10/сертификаты/реальные медиа не менялись. Тестовые серверы и браузер остановлены. Отчёт: docs/instructor-studio/d7-2a-course-metadata-draft.md, доказательства evidence/d72a/.
- Ожидается review владельца. D7.1/D7.2b/D7.3–D7.5 не начаты. Ограничения BrowserRouter/foreign history, in-memory drafts и отсутствие серверного undo/revision изложены в отчёте.

## D6.6 — integrated QA завершён, ожидается ручная приёмка (2026-12-01)

- Продолжена design/d6-learning-profile, HEAD ab28f5f. Release ref не менялся; все D6.1–D6.5, локальные settings и прежние untracked сохранены. Без staging/commit/push.
- Старый /tmp/d66-qa утрачен: предыдущие подтверждённые UI/API результаты (регистрация/зачисление, grants/Range/VTT, Guide с mock внешнего провайдера, quiz10/15fail и11/15pass, review/resubmit92/100, explicit completion100%, disabled certificates, access checks) отделены от новых результатов. Не заявляется повторное полное прохождение рабочего Course10.
- Новый настоящий Django8266 +Vite5266 +Firefox143.0.3, отдельная синтетическая SQLite/media/settings под /tmp/d66-resume. Обнаружены и исправлены три локальные причины320px/root200% overflow: несжимаемый dd диапазона рубрики, длинные локализованные заголовки заданий, auto minimum flex-текста завершения урока. Ничего не скрыто clipping и размер текста не уменьшен; shell/API не менялись.
- Финальный browser:30 ширина/тема/язык случаев +6 случаев320/root200% без overflow; один Guide, compact sidebar<=1024, Escape/focus restoration. Дополнительно lesson/Profile320EN200% без overflow. Это не native browser zoom, Chromium или полный WCAG/FPS audit. Представительные кадры просмотрены; долговечные доказательства docs/design/screenshots/d66/.
- Файловая SQLite ошибка была в тестах: прямой response.close() запускает request_finished/close_old_connections внутри TestCase.atomic. Исправлен только cleanup fixtures с немедленной ORM проверкой; production playback не менялся. Файловые video/attachments32PASS; полный релевантный Django244:243PASS/1SKIP. Frontend focused213PASS, full532PASS, lint/build/check/whitespacePASS.
- SHA-256 рабочей SQLite/settings совпадает с начальным снимком; все1200 исходно записанных файлов сохранены, отсутствующих нет. Изменения только разрешённых D6 файлов и новой документации. Course10 read-only is_published=False; Course8/сертификаты/реальные медиа не менялись. Тестовые процессы остановлены после проверки.
- Полный отчёт и команды: docs/design/D6_INTEGRATED_QA.md. D6 рекомендован к ручной приёмке с перечисленными ограничениями; D7/D8 не начаты. D8: native zoom/screen reader/Chromium/performance, отдельный private-cache follow-up.

## D6.5 — learning-first student Profile (2026-11-27)

- Continued design/d6-learning-profile at ab28f5f; release/ai-courses-v1 untouched. Existing D6.1–D6.4, local settings and all63 untracked status entries preserved. No staging/commit/push or backend/DB/media changes.
- Profile now orders compact account context → Continue learning → section navigation → enrolled courses → applications/name controls/issued certificates → activity. Continuation uses the first unfinished enrollment with an actual non-nullish next_lesson_id in existing API order, not inferred recency or invented curriculum. No next lesson gives a truthful fallback; unknown enrollments never become an empty state. Existing continuation/course URLs unchanged.
- Removed duplicate progress rings, keeping one accessible native progress bar and real lesson counts/percentage per course. Completed and no-next-lesson actions preserved. Profile-owned opaque course surfaces and quiet account header override shared glass only within Profile; existing Obsidian/Frost/Aqua tokens and theme mechanics unchanged. Mobile columns, wrapping, focus and reduced-motion refined; decorative activity heading eyebrow removed, statistics/calendar/history retained after learning sections.
- D6.2 loadProfile and auth-generation keyed private workspace unchanged. Presentation extracted as ProfileDashboard for reuse in tests; account/enrollment errors and retries remain independent. Navigation to independent sections survives account failure. Retained continuation explicitly says last-confirmed when enrollment refresh fails;403/401 still clear unavailable data through existing loader. No certificate policy or download/name workflow changes.
- Executed focused Profile/activity/certificates/session112PASS; complete frontend529PASS (11 added regressions), npm run lint/build and git diff --check PASS. Impeccable context/layout/craft-floor used; scoped layout detector returned no findings. Native frontend_reviewer independent source/final diff review found no blocker; reviewer did not run tests/browser.
- Real system Firefox143.0.3 native WebDriver BiDi, dedicated /tmp profiles and Vite5265 synthetic API adapter:30 width/theme/language combinations (1440/1024/768/390/320 ×light/dark×RU/KK/EN), keyboard anchors/visible focus, correct continuation and two progress bars for two fixture courses passed.15 additional localized empty/loading/account-error/enrollment-error/both-error cases retained independent applications/certificates/activity; contextual retry verified. Retained-data notice, late previous-account responses, account switch and logout subtree removal passed. Root font-size200% checks passed at1440/320KKdark; these are not full browser text-only zoom. Native keyboard browser zoom attempt did not change DPR/viewport and is NOT a passed200%browser zoom check. Separate reduced-motion check confirmed0s card/nav transitions. Final30-case layout matrix after the mobile reading-order refinement also passed; no document overflow, continuation before navigation. Representative final screenshots visually inspected.
- Evidence retained in /tmp/d65-browser/:results.json(46records),final-layout-matrix.json(30cases),reduced.json,zoom.json and1440/390/320-light/dark-profile.png/-activity.png;320-kk-dark-text200.png and320-kk-dark-reduced.png. Initial temporary server interruption/startup race produced connection-refused errors; managed startup/HTTP-ready retry completed successfully. No packages/browser installed. Fixture has no real accounts/API/database access or write paths; this is NOT authenticated Django E2E, PDF delivery verification, browser zoom acceptance or a full console/screen-reader audit. Temporary processes stopped after checks; files retained.
- Preservation comparison against /tmp/d65-before.json:1315 baseline records, no unexpected differences; working SQLite/settings/media unchanged by SHA-256. Index empty, HEAD/release ref remain ab28f5f. Owner review next; D6.6/D7 not started. D6.6 still needs full isolated authenticated Profile/learning/media/certificate regressions and actual browser text-only zoom/manual accessibility checks.

## D6.4 — quiz navigation and assignment readability (2026-11-27)

- Continued design/d6-learning-profile at ab28f5f; D6.1–D6.3 and local settings preserved, release branch unchanged. No staging/commit/push or backend/database/media changes.
- Quiz: compact real question count/progress/threshold, optional instructions disclosure, native expandable mobile question map at600px. Current/answered/unanswered targets remain accessible; mobile selection collapses map and focuses question legend, including same-question selection. Existing answers, confirmation, retry idempotency, results/history and scoring remain unchanged.
- Assignment instructions use conservative paragraphs separated by existing blank lines, retaining exact original textContent (including CRLF, list markers and whitespace), without Markdown interpretation or canonical edits. Each history revision shows its own canonical four-criterion scores; partial data never becomes zero or a fabricated total. Filename-specific removal labels localized RU/KK/EN; D6.1 pending fieldset/duplicate lock unchanged. Browser-confirmed320px intrinsic grid overflow fixed only for submission fields/controls.
- Executed focused assessment/quiz/assignment/Studio/session123PASS, complete frontend518PASS; lint, production build and git diff --check PASS. Native frontend_reviewer read-only review found no blocker, including follow-up narrow-layout CSS review.
- Real system Firefox143.0.3 through native WebDriver BiDi, dedicated /tmp profiles and isolated Vite5264 component fixture:30 cases (1440/1024/768/390/320 ×light/dark×RU/KK/EN) passed overflow, exact instruction text, rubric presence and keyboard question-map/focus checks. Resize preserved answers. Synthetic15-question confirmation/error/retry/success/history and idempotency check passed; long-filename removal by keyboard passed at320px. Separate320KKdark reduced-motion check confirmed0s choice transition. This is synthetic component verification, NOT authenticated Django/scoring/media/session E2E. No browser/package installation or full-app console/FPS claim.
- Evidence retained in /tmp/d64-browser/:results.json, matrix.json, reduced.json, long-file.json, browser-accepted.log;1440/390/320-light/dark-quiz.png and -rubric.png,320-kk-dark-reduced.png. Representative final320quiz/390rubric screenshots visually inspected; owner acceptance remains pending. Temporary test servers stopped after verification.
- Working SQLite/settings/media and all unrelated pre-existing file hashes verified against /tmp/d64-before.json. D6.5/D6.6/D7 not started; authenticated full-app regression remains for D6.6.

## D6.3 — lesson navigation and inline AI Guide (2026-11-27)

- Continued design/d6-learning-profile at ab28f5f without switching branches. Existing uncommitted D6.1/D6.2 preserved; release/ai-courses-v1 unchanged. No staging/commit/push/merge.
- Course navigation JS/CSS compact breakpoint now1024px, matching stacked reader layout. Desktop remains expanded; compact outline uses a bounded scroll area min(60svh,480px), native disclosure and existing current/completed/retry semantics. No curriculum/access filtering or progress semantics changed.
- Exactly one AI Guide now appears beneath the lesson header, before material/objectives/TOC/practice. Labelled inline region, expanded chevron, Escape close and existing toggle focus restoration; close/reopen retains questions/history. Existing session/lesson reset, cancellation and backend contract unchanged. No overlay, model/prompt/Groq changes or new UI copy.
- Reading-only CSS adjustments: section heading rhythm/anchor offset, material separation, neutral full objectives border, current lesson weight, media spacing and reduced-motion chevron. Dense instructional surfaces, native media controls, grants/Range/captions and canonical content unchanged.
- Executed: focused workspace/AI/video/attachments/session124PASS; full frontend502PASS; npm run lint/build and git diff --check PASS. Independent native frontend_reviewer found no blocker; SSR breakpoint/source assertions supplemented by real Firefox keyboard/resize fixture checks.
- Existing Playwright Firefox1553 was incompatible with current driver; no installation/global configuration changes. System Firefox143.0.3 successfully ran through native WebDriver BiDi with dedicated /tmp profiles and a separate Vite5263 synthetic component fixture. This is not authenticated Django/API or protected-playback verification.30 width/theme/language cases passed:1440/1024/768/390/320 ×light/dark×RU/KK/EN; no document overflow, single guide/current link, compact/desktop disclosure, keyboard guide focus/Escape/draft preservation. Synthetic guide response,200%root-text scaling (not browser zoom),320KKdark reduced-motion, and1440/320 reading/TOC/table/error-retry visibility checks passed. Observed JS errors0 only in the additional two reading checks, not an asserted full-app console audit.
- Temporary evidence: /tmp/d63-browser/results.json, reduced.json, reading.json and screenshots1440-light/dark.png,320-light/dark.png,320-kk-dark-reduced.png,1440/320-reading-dark.png. Screenshots visually inspected; no hardware-GPU/FPS claim. Real browser200%zoom, Chromium and complete authenticated lesson/media flows remain unverified in this phase. Test processes stopped after checks; files retained.
- Preservation: all1294 pre-existing protected/untracked and D6.1/D6.2 reference hashes unchanged, including workingSQLite/settings/media. D6.4–D6.6 not started. Owner review next.

## D6.1 + D6.2 — learning/profile reliability (2026-11-27)

- Continued existing design/d6-learning-profile at ab28f5f; prior uncommitted D6.1 preserved. Release ref stays ab28f5f; no staging/commit/push/merge or branch recreation.
- D6.1 retained: disabled pending fieldset, synchronous duplicate-submit lock, aborted/obsolete request suppression, retained draft/files on failure, localized external live status. No changes to upload policy, history, review, scoring or backend contracts.
- D6.2: Profile account/enrollments now load independently through utils/profileLoading.js. Contextual retries deduplicate pending reads and retain confirmed same-session data on network errors; denied resource data is cleared. Courses errors never become empty course lists. Activity, enrollment applications and existing certificates remain mounted independently; role-dependent certificate-name controls wait for confirmed account data. This does not change certificate behavior or policies.
- Entire private Profile subtree is keyed by auth generation and removed when unauthenticated; resource callbacks additionally check generation and disposal, aborting on cleanup. UI exposes account/course refresh separately, truthful loading/error/last-confirmed copy in RU/KK/EN. Existing Obsidian/Frost/Aqua composition and tokens preserved; no Profile redesign.
- Executed: focused assignment18 + profile14 + session57 =89PASS; complete frontend499PASS; npm run lint/build and git diff --check PASS. Independent native frontend_reviewer found no blocker. Tests use deterministic assignment hooks, real profile loader with deferred adapters, SSR and static wrapper assertions, not mounted browser session lifecycle.
- Browser MCP cannot launch its configured Firefox (expected Playwright executable missing); no installation, browser success, screenshots or mobile/focus claims. Actual keyboard/disabled-fieldset/session-remount/mobile checks remain for isolated browser verification.
- All1288 pre-existing file hashes match this run's preflight, including working SQLite, settings, media and untracked files. No Django or live-data mutation commands run. Previous D6.1 entry's SQLite hash change is historical and was not restored. D6.3–D6.6 remain unimplemented pending owner review.

## D6.1 — assignment submission input safety (2026-11-26)

- Owner-approved narrow change on new design/d6-learning-profile from ab28f5f; release/ai-courses-v1 remains at ab28f5f. No staging/commit/push. D6.2 not started.
- AssignmentSubmission locks text/file/removal controls with a native disabled fieldset during submission; a synchronous request ref rejects duplicate submits before rerender. AbortController/identity checks suppress late responses after unmount. Failed/cancelled requests retain the current draft; successful submission retains the existing history-refresh flow. RU/KK/EN live pending notice is outside the form's aria-busy region. No backend/API/policy changes.
- Verification: assignment18 + session57 =75 focused PASS; full frontend485PASS, lint/build and git diff --check PASS. Initial sandbox full run had fc-query EPERM in font tests; unchanged tests passed in the authorized rerun. Tests execute actual component handlers with deterministic hooks/deferred fake API, not browser events or real account E2E. Read-only native frontend_reviewer found no blocker.
- Existing config/settings.py, media and all pre-existing untracked files match the preflight hashes;59untracked entries preserved. Working SQLite hash changed after preflight (mtime11:25:01 local); this task ran no Django/API/database write commands. Cause is unconfirmed; do not claim database byte preservation or restore it. Concurrent local activity must be checked separately if needed. No media/course/certificate mutations were performed by this task.
- Review limitation: no actual browser focus/fieldset/session-remount verification in this stage. Aborting HTTP cannot undo a submission already accepted by the server; existing server conflict/ownership rules remain authoritative.

## Release unblock — rotated credentials and production handoff (2026-11-26)

- Supersedes the historical blocked entry below: owner explicitly authorizes removal of the public signing key, secure production settings and one release/ai-courses-v1 push. Existing D5/AI commits are preserved. No history rewrite.
- Real Groq smoke with rotated root.env key: HTTP200, synthetic non-sensitive context, no stale process override or credential output. This is separate from previous synthetic browser evidence.
- config.security provides private atomic/stable ignored local signing key; config.production requires a new environment secret, DEBUG=false, no fallbacks, private/public persistent media isolation, HTTPS/secure cookies and SMTP environment configuration. Existing unrelated local settings edits remain local. New signing key invalidates old sessions; users reauthenticate.
- Owner authorizes Course10 beta publication only in actual production after restore/smoke and existing Studio author/admin workflow. No local database writes/publication, certificate activation or Course8 changes. Handoff: docs/deploy/QUICK_DEPLOY_HANDOFF.md. Deployment remains pending; SMTP, proxy behavior and global throttle require operational verification.

## Urgent release — AI Guide implemented; credentials and push blocked (2026-11-26)

- Owner paused design work and authorized the release branch, local commits and a push only after the safety audit. Created `release/ai-courses-v1` from `88a9b85`, preserving local work. D5 is committed as `1cd2f7f` with the exact 30 approved paths. D6–D8, RAG, embeddings and certificates were not started.
- Added authenticated `POST /api/ai-guide/`. Existing `can_access_lesson` authorizes the server-loaded lesson title/text; no quiz keys, submissions or instructor-only records enter the prompt. Groq uses `openai/gpt-oss-20b`, a server-only key, stdlib HTTP, 25-second timeout, 16k context limit, 12 requests/min/user and private/no-store responses. The RU/KK/EN panel keeps chat in React state and cancels stale lesson/session requests.
- Final checks: backend 23 PASS (15 new +8 existing); frontend 475 PASS; focused 51 PASS; lint/build/system check/whitespace PASS. Chromium checked RU/dark/1440, KK/light/375 and EN/dark/320 against isolated Django8210/Vite5210/SQLite/media. The provider adapter was explicitly synthetic: send, loading, failed-input retention, clear, pending cancellation, lesson reset, 401/403 and overflow checks passed; page/console errors0. This is not real Groq success.
- Real Groq smoke used only synthetic, non-sensitive context. A standard User-Agent resolved the initial edge403, then Groq returned401 for the root.env credential. The key was not printed, changed or sent to the browser. A valid backend key is still required.
- Push remains **BLOCKED**: the active literal Django/JWT signing key in tracked `config/settings.py:23` is already exposed in `origin/master`. Settings and history were not changed; no push occurred. External production settings and rotation require a separate owner decision. The history audit scanned 2562 blobs; a SQLite backup in unrelated refs is not reachable from release HEAD. Never use `--all` or `--mirror`.
- Handoff: `docs/deploy/QUICK_DEPLOY_HANDOFF.md`. Vercel needs `VITE_API_URL=/api` and a same-origin API proxy for protected playback. Backend needs secure production settings, persistent DB/private media, shared cache and a production server. Nothing was deployed; certificates remain disabled and Course10 unpublished.
- All 117 live SQLite/settings/media hashes are unchanged; integrityOK/FK0; Course8 preserved. The root env/editor swap are ignored. Unrelated local work is preserved. Only explicit D5/AI paths enter local commits; use `git log` for the final AI commit hash.

## D5 — implementation verified, owner visual acceptance next (2026-11-25)

- D4 explicitly accepted by owner and committed as `88a9b85` on design/graphite-lime. D5 preserves its theme lifecycle and D3.3 Obsidian/Frost/Aqua materials. No D6 work or publication/certificate changes.
- Owner-approved horizontal catalog cards, open course title, independent access panel and continuous curriculum implemented using actual API fields. No invented covers/outcomes/progress; original decorative SVG only. Existing enrollment, draft access, review and protected lesson behavior preserved.
- Focused43PASS, fullfrontend466PASS; final CSS follow-up55PASS, lint/buildPASS; Django check0 and whitespacePASS. Backend unchanged. Real isolated Chromium48layoutcases+4finalmobilecases and enrollment open/approval201; synthetic Course10 student6modules16lessons, outsider404, Studio preview works. Firefox143 nativeBiDi16reducedcases+2finalmobilechecks, nooverflow; focus-ring verification remains manual. No sustainedFPS claim.
- Report/evidence/exact30-file proposed commit set: docs/design/D5_CATALOG_COURSE_REDESIGN.md. Preview http://127.0.0.1:5205/#course-library → isolatedDjango8205/SQLite/media only. QA enrollmentcourse hidden again. Do not treat temporary preview as deployment.
- LiveSQLite/settings/media117hashes unchanged, integrityOK/FK0, Course10draft; Course8preserved; indexempty/HEAD88a9b85. Existing unrelated WIP/untracked preserved. D5 uncommitted pending owner visual acceptance; do not automatically startD6.

## D4 — finalization / manual acceptance pending (2026-11-25)

- Continue existing implementation at HEADf18fda1, no redesign. Current patch fixes runtime native-failure fallback and filled-WAAPI release; source lifecycle assertion updated, theme-transition regression file preserved. Existing palette/glass/state/auth remain unchanged.
- Current focused13PASS, lint/buildPASS; previous fullfrontend462PASS retained as historical result. File-backed Django TestCase response.close failure deterministically reproduced (pair1error, affectedalonePASS); standardisolatedmemory36PASS/check0. No backend fix/settings change made to conceal it.
- Actual Chromium native reveal and Firefox143nativeBiDi fallback checked against isolatedAPI5204→8204. Firefox18normal+18reduced directional checks, form/rapid/persistence, realtabvisibility, protectedvideo115+captions, unsavedStudio textarea retained; stable7checksconsole0. Chromium37records/31uniquechecks: preserved assignmenttext, quizchoice, video115/captions andStudio draft; pageerrors0/forbidden8000requests0. Evidence in D4 report.
- Explicit snapshot cancel/skip cleanup verified by actual finalDOM and state snapshots; independentfrontend reviewer accepts capturedlogin contour/boundary only, not aFPS guarantee. HeadlessRAF median83.3msidle/133.2mstransition; sustained24FPS notestablished. HardwareFirefox visual acceptance required.
- Report docs/design/D4_THEME_TRANSITIONS.md; preview http://127.0.0.1:5204/ temporaryisolatedDjango8204. LiveSQLite/settings/media117hashesunchanged, integrityOK/FK0, Course10draft; Course8preserved; indexempty. No staging/commits/push/D5.

## D3.3 — materials verified, owner visual approval pending (2026-11-25)

- Preserved D3/D3.1/D3.2 WIP and composition. A38/B48/C28/D96 material hierarchy, original static edge-normal SVG on header backplate only; nested Studio filters removed. Reading/forms remain dense. No API/auth/content changes.
- Chromium actual public/Studio/Profile/course/lesson and protected playback/captions inspected; Firefox143 native BiDi12public cases plus normal/reduced material lab. Firefox uses frost fallback; headless SWGL blur unproven, no cross-browser optical equivalence claim. Owner hardware Firefox review required.
- Frontend452PASS, final focused23PASS, lint/build PASS; isolated Django36PASS/check0. Original filter pixel A/B difference13.816 light/13.844 dark; liquid computation median2.70ms/p954.10ms, not FPS.
- Working SQLite/settings/media117hashes unchanged; integrityOK/FK0, Course10draft, indexempty/HEADbc05bef. Isolated preview http://127.0.0.1:5199/ (temporary API8199). Report docs/design/D33_LIQUID_GLASS_MATERIALS.md. D4–F7 remain future, not authorized execution.

## D3.2 — implementation and resumed verification complete (2026-11-25)

- Owner approved Obsidian/Frost/Aqua and optical-lens concept; D3/D3.1/D3.2 visual delivery still awaits manual acceptance. D3.2 extends existing WIP, not rollback. Original deforming Canvas light field, pointer/idle OpticalCompanion,68/72% glass hierarchy, all-route Studio sidebar and expanded workspace implemented; existing APIs/roles/draft/save/media contracts preserved.
- Recovered448frontend PASS from pre-interruption; final focused22PASS after KK wrapping correction, lint/build PASS. New isolated Django run74PASS/check0; earlier sandbox async stall and timestamp-dependent existing DOCX fixture failure documented separately, not concealed by final pass.
- Real Chromium54visits/assertions incl26Studio matrix cases+public/preview/Profile/dirty editor/assessment/media; independent18KKpubliccases and final13Studio-image review. Dirty draft survives actual workspace reload/stay; discard works.113play+seek and115VTTshowing verified. Firefox143 native BiDi prior8authcases and idlepixel/draw evidence retained; reduced-motion verifiedChromium only. Shared-headless observed8–13draws/s vs target24: no guaranteedFPS/low-power claim.
- Report docs/design/D32_UX_UI_MOTION_REFINEMENT.md; screenshots/d32/verification.json and4.8sUI screencast. Working DB/settings/media117hashes unchanged, integrityOK/FK0/Course10draft, indexempty/HEADbc05bef. Preview5199/API8199 now use fresh /tmp/ai-d32-resume-ibi2xm6_ copy; no live writes. Enrollment evidence anonymized; private diagnostics retained outside docs.
- Historical D3.2 handoff: D3.3 was next at this checkpoint; current D3.3 result is recorded above. Updated D3.2–D8,F1–F7 roadmap targets two-course v1.0 plus source-grounded RAG/LLM tutor, production/HTTPS; additional courses deferred until launch. No publication/issuance/deployment/newfeatures authorized by this entry.

## D3.1 Liquid Glass refinement (2026-11-25)

- Owner rejected D3 visuals; current replacement direction is Obsidian / Frost / Aqua, not mandatory Graphite/Lime or historical Amethyst. PRODUCT.md and DESIGN.md now describe the authorized direction. D3 work preserved and refined, no rollback.
- Continuous original ASCII torus, independent bounded hero parallax, visibility-aware SVG liquid currents, selective frosted surfaces; recomposed auth, footer and Studio overview only. Existing contracts/routes/permissions unchanged; D4–D8 remain pending owner visual approval.
- Actual Chromium against isolated Django/SQLite:64 page/size/theme/locale cases, no overflow; idle motion, scroll, reduced-motion, keyboard/password controls and synthetic-author Studio checked. 442 frontend tests, lint/build/check/whitespace pass. Native frontend_reviewer: ship, not owner approval. Report and exact evidence: docs/design/D31_LIQUID_GLASS_REFINEMENT.md and screenshots/d31/verification.json.
- 117 protected DB/settings/media hashes unchanged; read-only integrity OK/FK0/Course10 draft; index empty, HEAD bc05bef. Preview http://127.0.0.1:5199/ with isolated API8199. Impeccable sidecar synchronized; remaining DESIGN size advisory documented, no auto-compaction or unrelated settings changes.

## D3 landing composition complete (2026-11-25)

- On design/graphite-lime from bc05bef: new open asymmetric HomeHero, original deterministic ASCII cube→folio scroll sculpture, three-step unboxed workflow, real catalog and compact closing. Old hero cards/orbits/particles/showcase/SignalStory disconnected from landing, files preserved. Existing CourseCard/API/filter/enrollment/nav/auth behavior unchanged; one existing direction selector retained. RU/KK/EN landing copy added.
- Owner confirmed beginner→available-courses scenario and information→structure→practice metaphor. Actual Chromium + real Django/SQLite copy:24 size/theme/locale combinations (1440/768/390/320),6 scroll frames, reduced/static mobile fallback, idle/offscreen draw pause, focus/anchor/mobile dialog; real public API count1 matched rendered catalog. Independent native frontend_reviewer disposition ship, no material fixes; fine mobile glyphs remain non-blocking refinement.
-438 frontend tests passed,0failed/skipped; lint/build/Django check/whitespace PASS. Original license wording preserved with LF/trailing-space normalization and upstream/local license hashes; five font binaries unchanged.117 protected baseline hashes unchanged; live integrity OK/FK0/Course10 draft. No DB/settings/media/content/auth/route/staging/commit/push changes.
- Evidence and exact files: docs/design/D3_LANDING_REDESIGN.md, screenshots/d3/verification.json. D2 DESIGN.md and existing skill sidecar preserved; reported setup drift not repaired unasked. Temporary isolated preview5198/API8198 left for owner visual review. D4–D8 not started; next owner must personally assess D3 before authorizing D4.

## D2 design system — Graphite & Lime (2026-11-24)

- Branch design/graphite-lime, HEAD888317e retained. D2 changes shared tokens/index/ui CSS only; all old v2 token names preserved. Local Noto Sans400–800 and IBM Plex Mono400 include OFL/provenance; tested RU/KK/EN cmap, Manrope evaluation rejected for missing Kazakh glyphs. DESIGN.md and .impeccable/design.json capture current foundation.
- Isolated actual Chromium component matrix:30 combinations (1440/1024/768/390/320 × light/dark × RU/KK/EN); focus/tabs/dialog Escape/reduced-motion and custom font loading checked. Actual isolated Django smoke: login, course/lesson115/assessment116/Profile/Studio curriculum and protected video with VTT. No full assessment/CRUD E2E repeated. Two harness-only Studio probes preserved and excluded in screenshot manifest.
- Full frontend431/431 tests passed, focused7/7 font/state checks, lint/build/check/whitespace passed. Manual Impeccable detector retains11 legacy page warnings/advisories, none in changed shared foundation files; no blanket suppressions. Native frontend_reviewer found no D2 blocker; demo worker prepared isolated fixture.
-117 baseline hashes (SQLite/settings/media) unchanged; SQLite read-only integrity OK/FK0/Course10 unpublished. No backend/API/auth/route/content/media changes or staging/commit/push. Exact evidence: docs/design/D2_DESIGN_SYSTEM.md and screenshots/d2/verification.json. D3 not started; next separate authorization: homepage and ASCII Scroll.

## D1 visual audit — Graphite & Lime (2026-11-24)

- Branch design/graphite-lime,HEAD888317e (D0). Impeccable init/PRODUCT preserved. Independent native A(frontend_reviewer) and B(browser_qa detector/source) completed; main agent real isolated Django/Vite/Chromium captures. No UI/backend/workingDB/settings/media changes.
-56JPEG baseline includes6test-infrastructure-outage states and restored mobile dark/happy states; manifest paths/hashes under docs/design/screenshots/d1/. Desktop1440/mobile390,320lesson,768home/KK/EN/reduced-motion spots; not all screen×locale combinations, no new fullCRUD/E2E.
-Design27/40; tentative technical15/20; no confirmedP0/P1,4P2/1P3 (assignment wall oftext, Profile taskpriority/errorcopy, mobilequiz preamble, duplicate direction controls). Detector11stylistic signals not11bugs. Source font NotoSans is system-provided,delivery requiresD2decision.
-Recommended singlehomepageeffect ASCII Scroll with native scrolling/staticfallback, no newdependencies. D2–D8 remain planning only. Reports: docs/design/D1_VISUAL_AUDIT.md and REDESIGN_ROADMAP.md. Course10 stays unpublished; next step separatelyauthorizeD2.

## Product context — Impeccable init (2026-11-24)

- Owner confirmed broad beginner audience (students, educators, university staff, entrepreneurs, professionals), existing architecture/business rules/access/RU-KK-EN preserved. Root PRODUCT.md records durable product truth; .impeccable/config.json records owner-selected code-first workflow.
- Owner explicitly replaces Amethyst Motion/Cinematic as the mandatory future direction with planned Graphite & Lime: professional technological minimalism, expressive typography, monochrome ASCII, scroll motion and smooth theme transitions. Current UI is unchanged; this is authorization of direction, not a completed redesign. Older incumbent-style instructions are historical relative to this explicit owner decision.
- Init only: no DESIGN.md, app/DB/media/settings changes, live injection/server, staging/commit/push. Live configuration targets frontend/index.html; detect-csp returned no policy signals. Screen scope and implementation are separate future tasks.

## Latest preparation — C5 publication readiness (2026-11-24)

- HEAD30c310f, feat/studio-course-authoring. C4 real isolated API/Chromium verified6modules/16lessons,9videos/4audio/5VTT,10/15fail/11/15pass,projectreject/resubmit/approve92,progress16/16,disabledissuance; see docs/courses/course10-student-e2e-c4.md. Owner reports C1/C2 applied; current read-only dry-runs confirm KEEP.
- C5 CourseReviews404 now neutral unavailable RU/KK/EN, no posting/retry; auth/network errors retained, published-only backend unchanged. Actual bug was enrolled draft overview; dedicated instructor preview has no reviews component. Targeted Chromium verified both using existing isolated copy.
- Live read-only publication:5technical gates pass, source_reviewed/assessment_reviewed false,no requests,Course10 draft. Owner must acknowledge and administrator approve; none done. Description still summarizes onlyModule1: editorial recommendation, no text changed. Certificate global/policy/issuer disabled,origin absent; separate owner decisions, not publication gates.
-87Django passed/1skipped;3frontend files passed,lint/build/check/whitespace passed. Working DB/settings/media preserved; no staging/commit/push. Exact paths, owner checklist, certificate rehearsal and116futuretext: docs/courses/course10-publication-c5.md.

## Latest implementation — C3.1 per-grant playback cookies (2026-11-23)

- From76710ba on feat/studio-course-authoring: grant-specific numeric selector URL, distinct cookie name+exact Path, signed gid/DB PK/nonce binding and exact-cookie DELETE fix overlapping A/B response collision. Legacy route accepts only old signed cookies withoutgid with all original access/TTL checks; no schema changes. Frontend accepts both protected URL versions, P0 cleanup/StrictMode retained; old cached JS requires refresh when deploying both sides.
-41Django and64frontend tests,lint/build/check/whitespace passed. Actual isolated Django/SQLite/media+Chromium:33active113 playback/seek checks as student/Studio author, repeated/fast navigation, delayed A afterB; A revoked403/B Range206; outsider denied. Two tabs and114VTT native9/6cues passed. Original active-player403 no longer reproduced; intentionally revoked/disposed requests still deny.
-117working SQLite/settings/media hashes unchanged;Course10 draft,C1/C2/Course8/certificates preserved. Test servers stopped; no staging/commit/push. Native security reviewer no blockers. Details/compatibility limits/exact files: docs/courses/video-playback-c31.md.

## Latest diagnosis — lesson113 intermittent playback403 C3 (2026-11-23)

- From76710ba on feat/studio-course-authoring: real isolated Django/SQLite/media+Chromium with synthetic student/author reproduced early403 without delay and with controlled old-response delay. Two overlapping same-attachment grant responses share a cookie; late obsolete Set-Cookie overwrites active cookie, cleanup revokes it, next Range denies revoked grant despite valid user/access/hash and unexpired TTL. Reopen can recover. Fresh outsider denied lesson/grant/file.
-36Django and61frontend existing tests pass; lint/build/check/whitespace pass. Additional temporary race regression intentionally fails1assertion, confirming missing coverage/fix. No production source fix made: user asked diagnosis/proposal. Proposed robust fix is per-grant cookie/path isolation retaining authorization/revocation/P0; requires follow-up implementation and green regressions.
-117working SQLite/settings/media files hashes unchanged,Course10 unpublished,C1/C2 intact,no migrations/staging/commit/push. Isolated servers stopped. Exact request/response/server booleans, reproduction and limitations: docs/courses/video-playback-c3.md.

## Latest verification — Course 10 C2 choice order (2026-11-23)

- From4bf1338 on feat/studio-course-authoring: Quiz5 read-only published/70%/15questions/60choices/0attempts; Course10 draft. C1 preserved.
- New pinned reorder_course10_quiz5 changes only32 QuizChoice.order in place, balanced correct positions4/4/4/3; exact before/after checks, attempts-before-transition STOP, verified backup and SQLite IMMEDIATE transaction. Canonical Module6 quiz choices reordered identically; texts/keys/IDs/history/statuses unchanged. Normal Studio locks retained.
- Isolated SQLite copy/primitives rehearsal and real student API confirm ID/key preservation, new order and identical10/15fail vs11/15pass. KEEP preserves later synthetic history.69isolated tests/check/whitespace passed; independent native security review no blockers. No CLI apply/live writes; SQLite/settings hashes unchanged; no migrations/media/frontend/staging/commit/push. Details and future commands: docs/courses/course10-quiz-order-c2.md.

## Latest verification — Course 10 C1 editorial corrections (2026-11-23)

- From c7f9aa7 on feat/studio-course-authoring: historical Module1 DOCX is preserved; explicit C1 source overlay replaces lesson102 grading with ungraded self-checks. Module6 canonical lesson116 and final project now share required materials, optional adaptation (absence cannot reduce any criterion), four existing0–25 explanations and a temporary certificate-issuance-disabled notice. Quiz JSON and review algorithm unchanged.
- New correct_course10_editorial defaults to preview; exact before/after conflict checks, verified SQLite backup and atomic apply change only102text/section metadata,116text,and existing assignment description. Rehearsed on /tmp SQLite copy;4fields only, idempotent, real Studio/student API instructions agree.79isolated Django tests,system check and whitespace pass; no new GUI test/frontend changes.
- Working SQLite/settings/DOCX hashes unchanged; Course10 unpublished, no marks/policies/publication/quiz/live writes. Quiz5 published with0attempts; existing Studio lock prevents safe normal editing. Separate C2 should preserve IDs/keys/history through an explicitly approved order-only operation; not implemented here. No stage/commit/push. Exact wording, commands and limitations: docs/courses/course10-editorial-c1.md.

## Latest implementation — Studio lesson section creation (2026-11-18)

- Continued from101848f on feat/studio-course-authoring. Existing lesson editor can append heading+text using text_content/source_sections and the same atomic PATCH; first heading explicitly wraps existing plain text. Local pending fields participate in dirty guards, are excluded from API, and preserve newer input/save-race renames. New anchor validation rejects empty/ambiguous/orphan collisions; legacy plain/teaching-block editing retained, no schema changes.
- Preview now links to the Studio quiz editor; publication gate label accurately says a quiz exists and all quizzes validate. RU/KK/EN updated.46 isolated Django tests,42/42 frontend files, lint/build/check/whitespace passed.
- Actual Chromium with real isolated Django/SQLite verified course→lesson→two UI-created sections→save/reopen→SRT placement→student preview/download, rename/move regression, dirty confirmation, blank/duplicate rejection and390px no horizontal overflow. No manual API metadata creation or mocks. Test course stayed unpublished; servers stopped.117 working DB/settings/media hashes unchanged. No stage/commit/push. Exact files/evidence: docs/instructor-studio/section-creation-101848f.md.

## Latest implementation — Instructor Studio S6 publication readiness (2026-11-18)

- Continued from5f370ee on feat/studio-course-authoring. Publication shows real saved status, existing seven server checks, actionable Studio links and existing student-preview route; recommendations are explicitly nonblocking. Moderator review link remains role-gated. Pending/stale-request guidance explains reject/resubmit; no server publication rules or API changes.
-24 isolated Django tests and41/41 frontend files passed; final focused file4cases passed after test-only update. Lint/build/check/whitespace passed. Actual Chromium fixture verified blocker→quiz save→preview→request→moderator approval→published UI, with in-memory API only. Server workflow verified separately on synthetic Django records; no real authenticated publication browser test.
- Course10 read-only: unpublished,6modules/16lessons; content/quiz gates pass, source/assessment acknowledgements absent. SQLite/settings hashes unchanged, Course8/live media/certificates preserved. No stage/commit/push. Exact files/evidence: docs/instructor-studio/s6-publication-readiness.md.

## Latest implementation — Instructor Studio S5.2 quiz authoring (2026-11-18)

- Continued from S5.1 checkpoint9a4386b on feat/studio-course-authoring. Existing quiz API/validation/attempt locks reused; no backend functionality or schema changes. Integer0–100 threshold, existing question/choice caps, per-editor radio groups, RU/KK/EN grading/disclosure guidance and same-scope refresh retention added.
-72 isolated Django tests and40/40 frontend test files passed; lint/build/system/whitespace passed. Actual Chromium in-memory fixture verified edit/key/threshold, failed-save retention, retry, refresh and reopen. No real authenticated course editing/student submission performed. Existing attempt snapshots and key visibility verified separately in isolated backend tests.
- SQLite/settings hashes unchanged; Course8/10/live media/certificates preserved and Course10 unpublished. No stage/commit/push. Exact files/evidence/manual follow-up: docs/instructor-studio/s5-2-quiz-authoring.md.

## Latest implementation — Instructor Studio S5.1 final assignments (2026-11-18)

- Resumed existing WIP on feat/studio-course-authoring from f2c4b87. Studio can now select/save/reopen final_media_project using existing description/type/learning_activity; no separate title field or new schema. Description is explicitly name+instructions; actual text/files policies are explained in RU/KK/EN.
- Four fixed0–25 rubric criteria are read-only in Studio and shared student instructions. Existing review, submission, published/ownership locks and selection-map behavior retained. Failed saves retain draft; same-list refresh keeps forms; create success resets only submitted fields.
-42 isolated Django tests and39/39 frontend test files passed, plus lint/build/check/whitespace. Actual isolated Chromium observed create/edit/rejected save/retry/reopen/student preview with exact multiline instructions and ordinary assignment preservation; EN1440dark/RU390light/KK320dark without overflow or uncaught page errors. In-memory API only; real authorized account flow remains manual. Native frontend/security read-only reviews ran across initial/resumed work.
- Working SQLite/settings hashes unchanged, Course10 unpublished, Course8/live media/data untouched. No migrations/stage/commit/push. Exact files/evidence: docs/instructor-studio/s5-1-assignment-authoring.md. Quiz editing and certificate settings remain out of scope.


## Latest implementation — Instructor Studio S4.1 attachment moves (2026-11-16)

- From `1a6894a` on `feat/studio-course-authoring`: existing attachment manager shows saved placement/unresolved anchors and each video's unique linked WebVTT. Eligible video/audio/SRT can move to saved student-renderable sections; video+VTT move atomically, direct VTT moves and ambiguous groups/destinations reject.
- New owned unpublished lesson attachment placement PATCH checks saved ordered headings, expected source and subtitle ID. Only after_section changes; IDs/files remain. S2.1/S3 retained; moves block pending title renames/lesson saves, media refresh preserves unsaved text. No migrations or live data changes.
-41 isolated Django tests,38/38 frontend test files, lint/build/check/whitespace passed. Actual isolated Chromium observed pair move/reopen/student preview+same track, dirty preservation, pending rename guard and localized errors at EN1440dark/RU390light/KK320dark without overflow. Mock API only; real authenticated flow remains manual. Native frontend/security reviewers ran read-only.
- SQLite/settings hashes unchanged, Course10 unpublished, Course8/live media preserved, index empty; no stage/commit/push. Exact files/API/limitations: `docs/instructor-studio/s4-1-attachment-placement.md`.


## Latest implementation — Instructor Studio S3 section inventory/rename (2026-11-16)

- On `feat/studio-course-authoring`, starting at `2050986`: existing lesson sections now show ordered media including video/VTT and unresolved anchors; plain-text lessons retain fallback. Only existing heading renaming is added, no add/delete/reorder.
- Exact title anchors remain the model contract. Explicit rename intents are validated and applied through the existing atomic lesson PATCH, updating body/source sections/image placements/all matching attachment anchors together, preserving media IDs/files. Stale/ambiguous/colliding references reject; owner/published locks retained. No migrations.
- S2.1 drafts/dirty confirmation/save races preserved, including raw invalid title input and newer renames while saving. Display-only stale-prop aliases are attachment-ID scoped; reused headings cannot redirect another asset.
-32 isolated Django tests,37/37 frontend test files, lint/build/system/whitespace checks passed. Actual isolated Chromium observed rename/refresh/stay/failed save/pending save/reopen/student video+VTT placement/plain fallback; EN1440dark/RU390light/KK320dark without page overflow. Mock API only; no real authenticated Studio verification. Native frontend/security read-only reviews ran.
- Working SQLite/settings checksums unchanged, Course10 unpublished, Course8/live media/data untouched. No stage/commit/push. Details/files/manual checks: `docs/instructor-studio/s3-section-renaming.md`.


## Latest implementation — Instructor Studio S2.1 (2026-11-16)

- Current branch `feat/studio-course-authoring` was created during S1 from local checkpoint e669aaa (five P1O commits complete). Existing local settings/untracked assets preserved. S1 discovery is in chat; no source changes were made during that audit.
- S2.1 retains same-course/path/session workspace data during background refresh, preserving keyed lesson drafts while outline/media props update; refresh errors offer retry. Initial load/permission/session boundaries retained.
- Lesson saves acknowledge submitted baseline only: failed saves retain edits; newer typing during PATCH stays dirty. Localized close/switch/router leave confirmation and beforeunload added. Early inert POP dispatcher in main.jsx is required before BrowserRouter; see DECISIONS and `docs/instructor-studio/s2-1-draft-stability.md`.
-36/36 frontend test files, lint(no warnings), build and whitespace checks passed. Actual isolated Chromium fixture reproduced before loss and passed after flows (refresh/upload/reorder/stay/discard/save races/Back; EN1440,RU390,KK390). Mocked API only; real authenticated Studio/backend flow and native prompt appearance remain manual. MCPFirefox unavailable. No backend/DB/settings/course/media/assessment changes, staging, commit or push.


## Latest checkpoint update — P1M whitespace safety (2026-11-13)

- P1L staged272 approved files but final cached whitespace check found25 findings in13 files. P1M removes only whitespace from11 unpinned source/docs/transcript/storyboard files; preserves2 Lesson114 VTT byte-for-byte because integration/production manifests and protected attachments pin their hashes.
- New root `.gitattributes` uses2 exact root-anchored paths with only `whitespace=-blank-at-eof`. No global whitespace disable, hash rewrites, media changes or approval rewrites. Existing render gates remain authoritative.
- Planned index now273 paths in5 groups31/21/18/176/27. Small verified pre-change archive stored privately outside repo. No commits/push/publication/DB/settings changes. Cached whitespace check passes;9MP4/5VTT source and14 protected-file hashes unchanged;27 isolated integration tests and115 verifier passed. Additional114 production suite:5pass/1pre-existing obsolete snapshot assertion failure (before snapshot compared against approved after canonical). Do not alter historical snapshot or approved content to satisfy it; review test separately before commits.


## Latest implementation update — P1K reproducibility (2026-11-13)

- Lesson115 now has an offline-generated npm lockfile preserving the exact existing Remotion4.0.540 graph; no installation/upgrades or shared node_modules changes. Restored read-only `npm run verify` plus5 verifier regressions; source-only mode explicitly excludes final-media QA. Existing content checks,4 mixer tests,5 verifier tests,6 pinned MP4/VTT assets and ESLint/TypeScript passed.4 isolated Django Lesson115 integration tests passed; system check clean.
- Checkpoint plan retains5 groups,272 unique explicit paths (31/21/18/175/27), including P1I PDF source/tests/report and115 lock/verifier. No stage/commit/push. P1J recovery archive predates these P1K sources; preserve an incremental source snapshot or separately authorize checkpoint commits.
- Approved videos and hashes unchanged. Adding scripts changes the render gate input set: historical approvals preserved; future rendering requires a new matched owner approval. No rerender needed for existing finals. External music/narration/model environment remains an archive dependency.
- Owner reports real Firefox certificate viewing/downloading successful after P1I; not a new automated browser check. Public verification/origin configuration still separate and disabled. DB/settings/course/publication/policies unchanged. Details: `docs/courses/checkpoint-readiness-p1k.md`.


## Latest implementation update — P1I optional verification for private PDFs (2026-11-13)

- Owner PDF delivery no longer depends on public verification configuration. Existing download route accepts `?preview=1` for inline, defaults to attachment; authentication/ownership, revoked/evidence guards and private/no-store retained. No URL is derived from Host. QR/link is omitted unless verification is enabled and an explicit valid origin is configured. Stored certificate name/course/issuer/date and all records unchanged; issuance stays disabled.
- Profile now provides JWT-backed in-page PDF preview/close and download, scoped to session generation with Blob URL cleanup; hides unavailable public verification links using backend availability metadata. RU/KK/EN preserved. Native PDF viewer content in real Firefox remains unverified; headless iframe was blank, while actual generated PDF was parsed/rasterized successfully and browser download bytes matched.
-62 isolated Django tests:61pass/1expected skip;10 focused certificate tests;35 frontend files; lint/build/system/whitespace passed.6 browser fixture locale/width combinations checked controls, bytes, errors, logout and stale response rejection; no real API/accounts. Security reviewer found no confirmed defect. Live DB hash unchanged f8a79ad1a69953e3725cc58d43a85cc7459d13b0ce6aa3714a4db573e78c3c2e. Details/manual instructions: `docs/courses/certificate-pdf-p1i.md`. No settings/DB/media/course/policy modifications, issuance, staging/commit/push. P1G's earlier “origin blocks PDF” limitation is superseded; public verification/global gates remain.

## Latest implementation update — P1G private issued-certificate reads (2026-11-13)

- Authenticated own-list and existing guarded PDF download now use an ungated private read base, independent of issuance. Public verification, eligibility/status and API mutations remain feature-gated. Disabled-mode Admin policy writes/issuance/revocation are blocked; issuance and revocation services both enforce the flag. Existing certificate-name workflow and eligibility rules unchanged; no new routes/schema/frontend changes.
- Course8's existing owner can retrieve its stored card without reissuance. Real browser not tested. Local PDF remains blocked by missing trusted CERTIFICATE_PUBLIC_ORIGIN; tests use an explicitly synthetic trusted origin. Public verify/QR route remains unavailable in disabled mode by design. See `docs/courses/certificates-read-only-p1g.md` for the API matrix and manual checks.
- P1F backup reverified. Live database hash f8a79ad1a69953e3725cc58d43a85cc7459d13b0ce6aa3714a4db573e78c3c2e unchanged.57 isolated Django tests:56 passed/1 expected skip;2 frontend certificate/session files passed; system/whitespace checks passed. Native security reviewer found no confirmed defects. No settings/DB/media/course/policy mutations, issuance/revocation, publication, staging, commit or push.

## Latest diagnostic/fix update — P1F existing certificate visibility (2026-11-13)

- Course8 issued snapshot remains present, unrevoked, owned by user2 (the intended `student` account); current browser identity is unverified. Global `CERTIFICATES_ENABLED=False` closes certificate APIs with404. Profile incorrectly mapped that to an empty list; it now shows localized certificate-section unavailability, preserving the global gate and all issuance/authorization rules. Older snapshots do not require reissuance or new name confirmation merely to be listed when reads are available.
- Fresh consistent SQLite backup and read-only historical comparisons are documented in `docs/courses/missing-certificate-p1f.md`. Live hash f8a79ad1a69953e3725cc58d43a85cc7459d13b0ce6aa3714a4db573e78c3c2e remained unchanged throughout P1F; integrity/FK checks and backup counts passed. Name/confirmation fields differ from an available November11 backup, consistent with the owner's action; exact explanation of every historical file-byte change is not proven.
-44 isolated Django tests,8 focused certificate-render tests,57 session tests,35 frontend test files, lint/build, system/whitespace checks passed. Playwright MCP Firefox remains unavailable; actual authenticated Profile not tested. No config, backend runtime, model/schema, policy, course/content/media or real record changes, certificate issuance/revocation, staging, commits or pushes. Global gate/read-only existing certificate policy remains an owner decision for a separate task.

## Latest implementation update — P1D rubric UI validation (2026-11-12)

- Final-project review now validates four whole-number scores0–25 before confirmation/POST. Raw invalid input remains editable without rounding/clamping; empty input is not replaced by zero. Localized RU/KK/EN errors are associated with invalid fields, and attempted decisions focus the first invalid field. Existing backend validation, scoring rules, feedback, statuses and action error handling remain unchanged.
- Verification:8 focused assignment-review tests;35/35 frontend files; lint/build;16 isolated Django review/submission tests; system and whitespace checks passed. Existing Chromium fixture passed12 locale/theme/desktop-mobile combinations including blocked invalid requests, focus, approved/rejected payloads and simulated backend errors; zero real API calls or page exceptions. Vite QA WebSocket diagnostics occurred; this is not real-account verification. Native frontend reviewer reported no confirmed defects.
- Read-only real-account checklist and exact changed files: `docs/courses/module-6-ui-readiness.md`. Real authorized student/instructor browser checks remain outstanding. Working SQLite checksum unchanged; no backend, migrations, course/content/media/policy/publication changes, staging, commit or push. Previous P0–P1C and all unrelated working-tree changes preserved.

## Latest implementation update — P1B CourseDetail cache boundary (2026-11-12)

- `CourseDetailView.finalize_response` now sets `Cache-Control: private, no-store` on authenticated responses and all errors, including rejected credentials and access denials. Every CourseDetail variant also varies on `Authorization` and `Cookie`, including anonymous successes. Anonymous published content retains its existing cache policy; the catalog is unchanged. The enrolled-draft queryset, schemas and existing private/no-store instructor preview and lesson responses are preserved. No Django cache middleware is configured in the inspected middleware list. This prevents future compliant cache storage; previously stored responses are not retroactively removed by a new header.
- Added eight isolated cache-boundary tests: anonymous public response, authenticated public response, enrolled draft, owning author preview, unauthorized draft/preview, account switch/logout, invalid JWT and HEAD. Together with progress/enrollment/preview authorization regressions, 52 Django tests passed on an in-memory database with temporary media roots; system checks passed. Relevant frontend session-isolation, lesson-workspace and stability tests passed (3 files). Native `security_reviewer` performed an independent read-only source review and found no confirmed defect; it did not run tests or inspect database records. No frontend files changed, so lint/build were not rerun in this backend-only phase. Whitespace checks passed.
- Real authenticated browser verification remains unavailable: Playwright MCP cannot launch its configured Firefox because the executable is absent, and no authorized test session was supplied. No browser installation, login, credential extraction or mutating student action was attempted. P1A's fixture coverage is not evidence of a real-account journey.
- Manual read-only verification: in the student's existing normal browser session open `/lessons/100`; reload to exercise session restoration; check six modules and sixteen lesson links, expand Module 6 and navigate to `/lessons/116`; compare progress with the existing account history without completing anything. Inspect videos/subtitle controls on `/lessons/113`, `/lessons/114`, `/lessons/115`; do not submit assignments/quizzes or mark lessons completed. At 320/390px expand the curriculum and confirm it does not overlay the article. In Network verify authorized CourseDetail is 200 with private/no-store and Vary Authorization/Cookie; do not copy token headers. Check for unexpected 401/403/404 and console errors. Login itself and media/subtitle activation remain unverified here.
- Working SQLite SHA-256 before/after is unchanged (`3c45b29b552d7b4ef5f9b78c672c8146317b42c6ab0257cc2c2ef4e105e4ecb3`). No database, settings, migrations, content, media, publication or certificate-policy changes, staging, commits or pushes. Module 6 end-to-end testing can proceed after an authorized session is available; certificate issuance/publication is not enabled by this patch.

## Latest implementation update — P1A independent curriculum and progress (2026-11-12)

- LessonView now loads curriculum and enrollment progress independently. Each resource has its own loading/error state and retry; simultaneous retries are coalesced. A progress failure no longer hides the curriculum, and an outline failure no longer discards confirmed progress. Network failures retain and label the last confirmed progress; 401/403 remove stale access data and remain explicit errors. Missing progress never becomes 0% or an incomplete lesson marker.
- The workspace is keyed by lesson, session generation, and preview mode. Disposed/canceled requests cannot update replacement state. Instructor preview only requests its authorized curriculum and does not request learner progress. Existing P0 API/session code and backend authorization remain unchanged.
- Read-only working SQLite verification confirms Course 10 is unpublished with modules 34–37, 39–40 and 16 lessons (100–111, 113–116). No curriculum filtering depends on progress availability or publication assumptions in React.
- A real isolated Chromium fixture exposed an existing mobile CSS conflict: the 340px curriculum height limit combined with visible overflow let links overlap lesson material. The narrow fix restores natural-height compact disclosures below 900px and bounded scrolling at the intermediate layout. Final fixture QA passed 24 width/locale/theme combinations (1440/768/390/320; RU/KK/EN; light/dark), including all 16 links, progress-only keyboard retry, last-link focus, overflow, and sidebar/article geometry. No page exceptions or real API requests occurred. Screenshots and the temporary harness are under `/tmp/ai-courses-p1a-*` and `/tmp/ai_courses_p1a_qa.cjs`; this was not real-account testing. Playwright MCP itself could not launch its configured Firefox; the existing cached Chromium/Playwright-core was used without installing dependencies.
- Verification: 42 focused lesson-workspace tests passed; the complete 35-file frontend suite, lint and production build passed; 44 Django progress/enrollment/preview authorization tests passed on an isolated in-memory database, including six-module enrolled-draft visibility and denial to another student. Whitespace checks passed. The working SQLite checksum is unchanged; no content, publication, media, certificate-policy, configuration or migration changes, staging, commits or pushes occurred.

## Latest implementation update — frontend P0 session and refresh fixes (2026-11-12)

- `frontend/src/api.js` now validates the originating session for authenticated course-detail responses, including enrolled draft courses. The catalog remains anonymous; genuinely anonymous public responses remain usable across account changes. Same-account token rotation preserves the existing session generation.
- Refresh-only requests recover access before sending an authenticated request. Recovery shares the existing generation-scoped refresh flight; queued requests and delayed refresh results cannot adopt another account. Failed refresh clears the failed session and permits one anonymous fallback only for the explicit public GET/HEAD allowlist. Protected requests never fall back anonymously, and retries remain bounded.
- Regression tests reproduced failures before the patch. Completed verification: 56 session-isolation tests and 17 API stability tests passed; all 35 frontend test files passed; lint and production build passed; 33 Django enrollment/preview authorization tests passed using an isolated in-memory database; `git diff --check` passed. No real-account browser verification was performed.
- Remaining backend follow-up: enrolled draft `CourseDetailView` responses should explicitly use private/no-store caching. This P0 patch makes no backend, database, migration, course-content, media, or publication changes. The working SQLite checksum is unchanged from the audit. Existing unrelated working-tree changes remain preserved; no staging, commit, or push occurred.

## Latest implementation update — Module 6 foundation and certificate-name confirmation (2026-11-11)

- Added a student-owned certificate-name confirmation workflow in the current worktree. `users.0002_user_certificate_name_and_more` adds the normalized display-name field and server-side confirmation timestamp; `/api/my/certificate-name/` only addresses the authenticated student, and issuance snapshots only an explicitly confirmed value. The Profile UI and RU/KK/EN translations are present. This migration is **not applied** to the working SQLite database.
- Added `courses/management/commands/import_media_module_6.py` and `courses/management/media_module_6.json`. The default dry run proposes exactly one final-assessment module/lesson, one generic assignment, one draft 15-question/60-choice single-answer quiz at 70%, and one disabled scoped certificate policy. It has **not** been applied; Course 10 still has five modules and 15 lessons and remains unpublished.
- Rehearsed the three pending migrations — `certificates.0005_coursecertificatepolicy_required_lessons`, `progress.0005_assignmentsubmissionattachment_and_more`, and `users.0002_user_certificate_name_and_more` — against a fresh SQLite backup in `/tmp`, not the working database. The rehearsal passed integrity and foreign-key checks before/after, preserved reference counts, and made `/api/courses/` return HTTP 200 when pointed to the migrated copy.
- Focused isolated Django suite: 126 tests passed. Frontend certificate and assignment-submission tests passed; lint, production build, Django check, migration consistency, and whitespace check passed. No authenticated browser journey was run.
- The working `db.sqlite3` still lacks the three migrations, so its `/api/courses/` runtime error remains expected until the owner approves applying those reviewed migrations. Preserve the existing `backups/pre-migrations/db-before-migrations-20261111-091224.sqlite3` backup.

## Module 6 verification update — live records and rubric review (2026-11-11)

- The working database now reports the three migrations applied and contains Course 10 Module 6 ID 40 with one assessment lesson ID 116, one assignment, draft Quiz ID 5 with 15 single-choice questions and 60 choices, and a disabled Course 10 policy selecting exactly the 15 lessons in Modules 1–5. Course 10 remains unpublished; no Module 5 or Course 8 records were changed by this verification.
- The approved source and repository history define one Module 6 lesson; no canonical multi-lesson Module 6 plan was found. The lesson combines practical submission, final quiz, and completion/certificate guidance as separate platform entities.
- Final-project instructor review now accepts and stores four server-validated rubric scores (0–25 each) in the existing review-history JSON, returns the rubric total to instructor/student views, and still uses the existing attributable approve/reject/reopen workflow. No schema migration was needed for rubric scores.
- Focused verification after this change: 49 Django Studio/submission/certificate/import tests passed; frontend assignment-review, assignment-submission and certificate tests passed; lint, build, system check, migration consistency and whitespace checks passed. No authenticated browser session was available.

## Latest implementation update — certificate lesson scope (2026-11-10)

- `CourseCertificatePolicy` now has an explicit `required_lessons` selection. A nonempty selection is the exact lesson completion scope; when it is empty, `require_all_lessons=True` retains the legacy all-course-lessons behavior. The policy admin form rejects lessons from other courses, and server eligibility fails closed if an invalid cross-course relation is present.
- Added migration `certificates.0005_coursecertificatepolicy_required_lessons`. It was exercised by Django's disposable in-memory test database only and was **not applied** to the working SQLite database. `progress.0005` remains untouched and unapplied to the working database.
- No Course 10 policy or Module 6 records were created; Course 10 remains unpublished. Course 8 policy/data were not changed; the legacy fallback remains covered by isolated tests.
- Focused certificate/admin tests: 31 passed. Frontend certificate test file, lint, production build, Django system check, migration consistency check, and `git diff --check` passed. The frontend labels the scoped requirement in RU/KK/EN.
- No files were staged, committed, or pushed. Existing unrelated WIP remains preserved.

**Last verified:** 2026-11-10 (Lesson 115 V1–V3 Full HD final MP4s and WebVTT sidecars verified and integrated into Lesson 15; Course 10 remains unpublished). See the final record in [`V2_V3_COMPARATIVE_QA.md`](../../video-production/lesson-115-production/V2_V3_COMPARATIVE_QA.md).
**Branch:** `design/amethyst-motion`
**HEAD:** `e1ae750` — `test: document and validate the post-redesign checkpoint`
**Ahead of origin:** 4 commits. No staged changes were shown at the snapshot.

## Recent commits ahead of origin

| Commit | Scope |
|---|---|
| `28ff315` | Protected instructional video infrastructure, grants/range delivery, tests/docs |
| `ca684c3` | Course 10 Module 5 source/import package |
| `42455ca` | Cinematic frontend redesign Phases 1–3 |
| `e1ae750` | Post-redesign checkpoint validation/documentation |

Origin ref in the audit was `5cf26f9`, finalizing Module 4 Silero audio. No fetch/push was performed for this memory task.

## Working tree — preserve as-is

Tracked modifications:

- `AGENTS.md` — project-memory integration guidance; preserve.
- `config/settings.py` — intentional local change. Do not read into reports, overwrite, stage or commit.
- `courses/management/commands/import_media_module_5.py`
- `courses/management/media_module_5.json`
- `docs/courses/media-module-5-assets.json`

`git diff --stat` at the pre-Lesson-115 planning snapshot: 5 tracked files modified; inspect current diff before any later staging. No staged files were reported.

Untracked top-level status entries included:

- `.agents/` (large copied Remotion skill material; preserve and do not assume it is application source)
- `.local-cinematic-qa/`, `.local-video-test/`, `.vite/`
- `course_assets/module_4/` experimental audio, provenance/evaluation data, scripts and candidate directories; do not treat all candidates as approved deliverables
- `course_assets/module_5/m5-l13-v1-production/narration-preview.wav`
- Lesson 113/114 integration commands, JSON snapshots, tests and completion/planning docs under `courses/` and `docs/courses/`
- Module 4 audio scripts, legacy/provenance/license audit files and tests
- `docs/project-audit/` (four audit reports at this checkpoint)
- `docs/frontend-unslop-audit.md`, `skills-lock.json`, `video-production/`
- `video-production/lesson-115-production/` — new planning-only package with three Russian narration drafts, three timecoded storyboards, asset/Remotion/recording/audio-subtitle/QA guidance. No recording, narration audio, render, MP4, VTT, database attachment or import was created.
- `video-production/lesson-115-production/PRODUCTION_READINESS.md` — read-only host/tool and asset readiness audit. Actual CapCut Desktop and OBS were not detected in checked locations; authentic L15 source project/footage and approved L15 narration are missing from inspected project directories. Remotion/FFmpeg are locally available with the existing NVM PATH setup.
- Unusual file named `e modules 2-4 and inline learning media"` — suspicious/captured output-looking name; its purpose was not established. Preserve for owner review.

Before this memory work, the status had 60 entries using compact `git status --porcelain`. After creating this documentation, it has 61 entries; the only additional status path is the new `docs/project-memory/` directory. Recursively expanding untracked directories includes many more files. The untracked production tree is mixed source/output/cache/QA and must be reviewed path-by-path. Do not use broad add/clean/reset operations.

Exact compact untracked paths at the post-documentation snapshot:

```text
.agents/
.local-cinematic-qa/
.local-video-test/
.vite/
course_assets/module_4/m4-audio-production.json
course_assets/module_4/m4-l1-f1-natural-narration.mp3
course_assets/module_4/m4-l1-f1-synthetic-narration.wav
course_assets/module_4/m4-l12-ru-roman-room-after-v2.wav
course_assets/module_4/m4-l12-ru-roman-room-before-v2.wav
course_assets/module_4/m4-l2-f1-corrected-transcript.txt
course_assets/module_4/m4-l2-f1-speech.wav
course_assets/module_4/m4-l2-f1-synchronized.srt
course_assets/module_4/m4-l3-f1-clean-reference.wav
course_assets/module_4/m4-l3-f1-original.wav
course_assets/module_4/m4-l3-f1-processed.wav
course_assets/module_4/m4-room-noise-v2.json
course_assets/module_4/voice_candidates/README.md
course_assets/module_4/voice_candidates/evaluation.json
course_assets/module_4/voice_candidates/generate_candidates.py
course_assets/module_4/voice_candidates/lesson12-self-contained-dsp/
course_assets/module_4/voice_candidates/prepare_filter_v3.py
course_assets/module_4/voice_candidates/prepare_room_noise_v2.py
course_assets/module_4/voice_candidates/prepare_self_contained_dsp.py
course_assets/module_4/voice_candidates/requirements-evaluation.txt
course_assets/module_4/voice_candidates/ru_roman_refined/
course_assets/module_4/voice_candidates/test_candidates.py
course_assets/module_4/voice_candidates/test_filter_v3.py
course_assets/module_4/voice_candidates/test_roman_module4.py
course_assets/module_4/voice_candidates/test_room_noise_v2.py
course_assets/module_4/voice_candidates/test_self_contained_dsp.py
course_assets/module_4/voice_candidates/v5_cis_base_nostress-ru_marat.wav
course_assets/module_4/voice_candidates/v5_cis_base_nostress-ru_roman.wav
course_assets/module_4/voice_candidates/v5_cis_base_nostress-ru_zhadyra.wav
course_assets/module_5/m5-l13-v1-production/narration-preview.wav
courses/management/commands/integrate_lesson113_videos.py
courses/management/commands/integrate_lesson114_videos.py
courses/management/lesson113_quality_v2.json
courses/management/lesson114_quality_v2.json
courses/test_lesson113_integration.py
courses/test_lesson114_integration.py
courses/test_module4_audio.py
docs/courses/lesson-113-integration-complete.md
docs/courses/lesson-113-quality-v2-integration-plan.md
docs/courses/lesson-114-integration-complete.md
docs/courses/media-module-4-legacy-assets.json
docs/courses/module-4-audio-demonstrations.md
docs/courses/module-4-cleanup-inventory.json
docs/courses/module-4-elevenlabs-provenance.json
docs/courses/module-4-rnnoise-COPYING.txt
docs/courses/module-4-rnnoise-license-audit.json
docs/frontend-unslop-audit.md
docs/project-audit/
docs/project-memory/
e modules 2-4 and inline learning media"
scripts/generate_module_4_audio.py
skills-lock.json
video-production/
```

## Latest verified update — Lesson 115 final production and integration (2026-11-10)

- Course 10 / Module 5 / Lesson 115 now has exactly six protected attachments: three MP4s and three corresponding WebVTTs. Pair placements are after section 3 (attachment IDs 17–18), section 5 (19–20), and section 7 (21–22). The nine section anchors and lesson text hash were verified unchanged.
- Final files are in `video-production/lesson-115-production/out/final-bgm/`. V1 was preserved byte-for-byte from the owner-approved BGM candidate. V2 and V3 were rendered Full HD at 30 FPS, then muxed with the approved Minimal Tech Ambient configuration; their decoded video frames match their full-quality pre-mux renders.
- Final MP4 SHA-256 values: V1 `22a00b5d27549f993ef9c1c2d8205fbdf6ba28cbbe76e68ad547dcf0f4ae059f`; V2 `704519231eaf4dbc9733f1b4aa2c3fd57630ab63d4ce6601bd056885c031a2ae`; V3 `f8a08dc12683c102036e38e9627b14689b69e27567117315c2229a273ce298f3`. The VTT files are unchanged from their prepared subtitle sources.
- Verified pre-write backup: `.local-course-backups/lesson115-final-integration-20261109-211343-ef8297e3`. SQLite integrity is `ok`, foreign-key check has zero violations, and the snapshot records zero Lesson 115 attachments before integration. It includes protected-media and source-input archives. Earlier incomplete backup attempts remain preserved and were not used.
- The importer now reports `KEEP 6` with no changes. Focused integration and video playback tests, Django checks, frontend lint/build, SQLite integrity/FK checks, and an actual-data attachment-layout utility check pass.
- Real authenticated Firefox playback/subtitle activation was not verified in this session: no authorized browser session or Playwright MCP tool was available. Course 10 remains unpublished; no commit or push was made.

## Feature state from latest audits

- Course 10 (`ai-media-content`) had five modules and 15 lessons in the 2026-11-09 read-only snapshot. It was unpublished; do not publish without explicit approval.
- Lessons 113 and 114 video attachments were integrated in the audited database snapshot. Lesson 114 also had two VTT tracks. Their authenticated browser experience was not verified.
- Lesson 115 (lesson ID 115) has three structured objectives and nine sections. V1 (`m5-l15-v1-export-check`) has its original full-quality no-music master plus a separate, technically verified BGM listening candidate at `video-production/lesson-115-production/out/final-sentence/m5-l15-v1-bgm-candidate.mp4`; the source master and VTT are unchanged. Candidate QA is in `video-production/lesson-115-production/V1_PRODUCTION_QA.md`. Human listening/author approval remains pending; it is not attached. V2/V3 compositions, narration, timings, subtitles and BGM audio stems are present, but neither video has been rendered or visually reviewed. The 2026-11-09 database audit snapshot found no Lesson 115 media attachments; verify before any later import. Course 10 remains unpublished.
- Module 6 has no existing content or approved assessment design. Obtain author decisions before implementation.
- Course 8 is an independently published course with its own progress/quiz/assignment/certificate state. Preserve it.
- Project audit reports 01–04 are complete and linked from [PROJECT_OVERVIEW.md](PROJECT_OVERVIEW.md).

## Known issues and limitations

- Full Django test run was interrupted before a final result; it is not a passing result.
- Completed targeted tests in Audit 04: 28 enrollment, 48 quiz, 9 Studio-role tests; 34 frontend test files; lint/build/system/migration consistency checks passed at that time.
- Browser/authenticated flows were not verified in Audit 04 because servers were unavailable and no authorized test session was supplied.
- Local `check --deploy` reported a development email-backend error and seven deployment warnings. Production settings/topology are unknown; do not blindly change local settings.
- Audit 04 found Studio query growth and no identified cleanup for expired/revoked playback-grant rows. Impact/current row counts were not measured.
- Current settings/importer/manifest modifications were not re-reviewed in this memory task beyond status and diff summary.
- Host snapshot for the readiness audit: LMDE 7 / Debian 13 x86_64 VM, 8 vCPUs, 7.8 GiB RAM (3.1 GiB available then), 19 GiB filesystem space available then; Node 24.21/npm 11.19 in NVM but not on default PATH; Remotion 4.0.540 and FFmpeg/FFprobe 7.1.5 available. CapCut/OBS availability is not established outside the searched locations.

## Immediate next action

The owner has approved the V1 Minimal Tech Ambient music candidate and mix. V2 and V3 preview-only renders now exist at `video-production/lesson-115-production/out/previews-bgm-v1/`; comparative technical and representative-frame QA is recorded in `video-production/lesson-115-production/V2_V3_COMPARATIVE_QA.md`. V2/V3 still need owner visual/listening review. Do not render full-quality finals or attach any Lesson 115 media until separately approved. Arrange authenticated Lesson 114 verification separately. Before Module 6, request an author-approved structure and grading policy. Keep Course 10 unpublished throughout unless the owner explicitly changes that boundary.

## Context restoration links

- Stable overview: [PROJECT_OVERVIEW.md](PROJECT_OVERVIEW.md)
- Architecture and source locations: [ARCHITECTURE.md](ARCHITECTURE.md), [FEATURE_FILE_MAP.md](FEATURE_FILE_MAP.md)
- Content, database and media: [COURSE_CONTENT_MAP.md](COURSE_CONTENT_MAP.md), [DATABASE_MAP.md](DATABASE_MAP.md), [MEDIA_PIPELINE.md](MEDIA_PIPELINE.md)
- Verification and decisions: [TESTING_QA.md](TESTING_QA.md), [DECISIONS.md](DECISIONS.md)
- Prioritized work: [ROADMAP.md](ROADMAP.md)
- Root AGENTS integration proposal: [AGENTS_INTEGRATION_PROPOSAL.md](AGENTS_INTEGRATION_PROPOSAL.md)

## D7.3 — assessment drafts и review UX (2026-12-03)

На design/d6-learning-profile / ab28f5f реализованы общий guard тестов/заданий/проверки работ, baseline и безопасный pending-save, одно сообщение review-error, revision-conflict и сохранение других карточек при refresh. API и grading не менялись. Проверено: focused 107/107, frontend 583/583, Django isolated 108/108; lint exit0 с четырьмя прежними Dashboard-test warnings, build/check PASS. Настоящий Firefox + изолированный Django: 28/28, клавиатура/session 5/5, editor-layout 144/144, review-success/GET503 PASS. У общей страницы остаётся footer overflow при 390px/RU/root200 (4/144); Chromium и screen reader не проверены. Все изменения без staging/commit/push; D7.4 не начат. Подробности: docs/instructor-studio/d7-3-assessment-review-ux.md.

## D7.4 — publication readiness и permissions (2026-12-03)

На design/d6-learning-profile / ab28f5f завершён D7.4, без staging/commit/push. Сохранены D6/D7.3 и settings. Publication проверяет полноту семи серверных gates, отделяет советы, failed-refresh snapshot и stale pending; подтверждённые POST не возвращают повторные действия при GETfail. Assessment lesson query валидируется в пределах курса и проходит единый draft guard. Backend production-код/API/права не менялись. Focused124/full589 PASS; isolated Django27 PASS; lint exit0 с четырьмя прежними warnings, build PASS (chunk warning), check/whitespace PASS. Настоящий Firefox+отдельный Django: main17, navigation7, pending review2 PASS; layout144/144 рабочих областей, reduced/query true и Tab outline. Общий footer390RU/root200 остаётся (4 whole-page случая); Chromium/screen reader/nativezoom не проверены. Course10 read-only unpublished, рабочая SQLite/settings hashes сохранены. Отчёт docs/instructor-studio/d7-4-publication-readiness-permissions.md. Ожидается ручная приёмка; D7.5/D8/F не начаты.


## D7.5 — финальная интегрированная QA (2026-12-04)

Ветка design/d6-learning-profile, HEAD ab28f5f, без staging/commit/push. Настоящие Firefox+изолированные Django/SQLite/private/public media: UI создание курса/программы/разделов, парный video/VTT move и rename, quiz/assignment, enrollment approval, reject v1/resubmit v2/approve92 с историей, stale publication reject и новая admin approval только синтетического курса. Исправлены два подтверждённых guard gap: новый course draft и lesson pending-save после возврата к baseline; existing D6/D7 сохранены. Focused175/full590 frontend PASS, isolated Django194 PASS, check/build/whitespace PASS; lint exit0 с четырьмя прежними Dashboard-browser warnings, chunk>500kB warning. Account switch четырёх редакторов очищает private draft; staff/student403 и чужой author404 private/no-store. Firefox layout864/864 рабочих состояний PASS (12экранов×6ширин×2темы×3языка×2text-size);24 whole-page footer overflow. Native zoom не подтвердился, screen reader не проверен; shared footer390RU/root200 остаётся для D8. Рабочие db.sqlite3 и config/settings.py SHA совпадают со стартом, Course10 read-only unpublished. Полные границы покрытия, screenshot evidence и итоговая матрица: [D7.5](../instructor-studio/d7-5-integrated-qa.md). Ручная приёмка владельцем ещё требуется; D8/F не начаты.
