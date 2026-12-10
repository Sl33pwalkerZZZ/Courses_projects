# D7.4 — публикация, готовность и права Instructor Studio

Дата: 2026-12-03. Ветка `design/d6-learning-profile`, HEAD `ab28f5f`. D6/D7 сохранены незакоммиченными. D7.5/D8/F не начаты.

## Архитектура, проверенная по текущему коду

`studio/services.py`, `presentation.py`, `views.py`, `permissions.py`, `models.py` остаются неизменными.

1. GET `/api/studio/courses/:id/publication/` возвращает требования и историю.
2. POST по тому же адресу принимает literal boolean подтверждения, проверяет требования, блокирует course row и создаёт pending-заявку/event. Это **не публикация**. Одна pending-заявка защищена также ограничением БД.
3. GET `/api/studio/reviews/` доступен модератору. POST `/api/studio/reviews/:id/decision/` принимает approve/reject. Для reject обязателен комментарий.
4. При approve сервер повторно проверяет fingerprint и требования, атомарно публикует курс и его тесты, фиксирует решение. Изменившийся курс не одобряется; pending-заявку нужно отклонить и отправить новую.
5. Серверные статусы заявки только pending/approved/rejected; course имеет is_published. «Готов» — результат требований, а «устарела проверка» — пояснение к pending, не новый статус или API.

Реальные семь условий:

- непустое название курса;
- непустое описание;
- есть уроки, каждый модуль содержит уроки;
- у каждого урока есть название и основной text_content;
- существует хотя бы один тест и **все существующие тесты** проходят validate_quiz;
- применимое подтверждение проверки импортированных источников (либо импорт уже одобрен; без импорта условие выполнено);
- явное подтверждение проверки оценивания.

Не добавлены требования иметь тест в каждом уроке, заранее публиковать тесты, загружать медиа/субтитры, создавать assignment или включать сертификаты. Советы по ним остаются рекомендациями.

## Найденные проблемы и решения

До изменения `Publication` направлял к общей вкладке assessment без выбора урока, а Assessment инициализировал выбранный урок пустой строкой. Это подтверждённый разрыв исходников и ранее описанного E2E, а не новый before-browser прогон. Проверка готовности раньше принимала любой непустой список выполненных требований: неполный ответ мог выглядеть готовым. Pending не объяснял определимую по ответу потерю актуальности проверки.

Теперь `studioPublication.js` проверяет полный набор семи boolean требований. Неполные данные блокируют отправку и предлагают обновление. Сервер окончательно решает, допустима ли заявка.

Publication сохраняет последний snapshot при загрузке/ошибке, но показывает его как **непроверенный**, скрывает сообщение успешной готовности и запрещает мутации до успешного GET. Контекстный retry и история доступны. Подтверждённый POST сразу сохраняет pending локально, поэтому сбой следующего GET не возвращает кнопку повторной заявки. Аналогично решение администратора сразу отражается в карточке, не возвращая повторные действия при сбое refresh.

Когда полная pending-проверка возвращает `assessment_reviewed=false`, интерфейс объясняет устаревший fingerprint: создание pending требует этого подтверждения, а текущий API переносит его только при совпадении fingerprint. Это вывод из существующего контракта, отдельное поле stale не добавлено. При неполном payload такой вывод не делается.

Для новой заявки подтверждение assessment требуется заново, даже если старый snapshot сообщает met=true. Отказ/история/ошибки остаются видимыми. Повторные запросы блокируются существующим синхронным action lock; добавлены явные проверки busy/доступности/решения. Review-note и acknowledgement заморожены во время POST, есть aria-busy и live saving status.

## Контекстные ссылки и черновики

Backend выдаёт только `{key,label,met}`, без lesson ID. Используются уже авторизованные сохранённые workspace lessons:

- Если failing assessment относится к единственному существующему тесту, ссылка содержит `?lesson=<id>` его урока.
- Если тестов нет и урок ровно один, выбирается этот урок.
- Несколько тестов или несколько уроков без тестов: честная ссылка на общий редактор без предполагаемого ID.
- Другие блокеры ведут в settings/curriculum/assessment по существующим маршрутам.

Assessment выбирает урок из URL только при единственном совпадении в текущем курсе. Чужой, исчезнувший или повторённый параметр показывает локализованную подсказку и пустой выбор. Смена picker теперь является query navigation; тот же один StudioDraftScope защищает её и вкладки. D7.3 baseline/save-race механизм не заменён. Browser Back/Stay/Discard проверены на индексированной SPA-истории.

## Права и приватность

Активный author имеет доступ только к собственным курсам; active admin-role/superuser — ко всем. `is_staff` сам по себе не даёт Studio. Автор без административной роли не одобряет собственную заявку. Администратор с настоящими правами может одобрять свою заявку — существующий сервер не требует другого человека, новое ограничение не придумано.

Сервер проверяет pending, fingerprint, blockers, роль и ownership при каждом действии. Повторное решение/неактуальное approve отвергаются. Studio success/error ответы остаются private,no-store с Vary Authorization/Cookie. Frontend session-generation и role-keyed дерево сохранены. Новых endpoints, моделей, migrations и изменений permissions нет.

## Изменённые файлы D7.4

Изменены:

- `frontend/src/pages/instructor/Publication.jsx`
- `frontend/src/pages/instructor/Assessment.jsx`
- `frontend/src/i18n/locales/ru.json`
- `frontend/src/i18n/locales/kk.json`
- `frontend/src/i18n/locales/en.json`
- `frontend/tests/studio-publication-readiness.test.mjs`
- `docs/project-memory/CURRENT_STATE.md`
- `docs/project-memory/DECISIONS.md`
- `docs/project-memory/ROADMAP.md`

Добавлены:

- `frontend/src/utils/studioPublication.js`
- `frontend/src/pages/instructor/studio-publication.css`
- `frontend/tests/studio-publication-state.test.mjs`
- `frontend/tests/browser/studio-publication-runtime.mjs`
- `studio/test_publication_d74.py`
- этот отчёт и `docs/instructor-studio/evidence/d74/`.

Locale JSON сохраняют существующие parsed значения; при записи также нормализовано форматирование JSON. Shared shell, другие редакторы и backend production-код не изменены. `.local-d74-qa-20261203/` — локальная синтетическая среда с DB/media/profiles/учётными данными; **не включать в Git**.

## Автоматические проверки

Из `frontend/`:

```sh
node --test --test-isolation=none tests/studio-publication-state.test.mjs tests/studio-publication-readiness.test.mjs tests/studio-assessment-draft.test.mjs tests/studio-course-draft.test.mjs tests/studio-draft.test.mjs tests/studio-dashboard-actions.test.mjs tests/instructor-studio.test.mjs tests/session-isolation.test.mjs
node --test --test-isolation=none tests/*.test.mjs
npm run lint
npm run build
```

Focused **124/124 PASS**. Full **589/589 PASS**. Первый sandbox full run: 587 pass/2 fail из-за `spawnSync fc-query EPERM`; повтор с разрешением запускать утилиту прошёл без ослабления тестов. Lint exit0, четыре существующих warnings в неизменённом `tests/browser/studio-dashboard-runtime.mjs`. Build PASS с предупреждением о chunk>500kB; разделение bundle не входило в D7.4.

Из корня:

```sh
PYTHONPATH="$PWD/.local-d74-qa-20261203:$PWD" DJANGO_SETTINGS_MODULE=qa_settings .venv/bin/python manage.py test studio.test_publication_d74 studio.test_publication_readiness studio.tests --noinput --verbosity 1
PYTHONPATH="$PWD/.local-d74-qa-20261203:$PWD" DJANGO_SETTINGS_MODULE=qa_settings .venv/bin/python manage.py check
git diff --check
```

Django **27/27 PASS**, system check PASS. Использована in-memory test SQLite и отдельные media roots. Проверены семь gates, источник/assessment, request/duplicate/pending, stale→reject→fresh request→approve, повторное решение, автор/чужой автор/student/staff/admin, отзыв роли, private/no-store success/errors. Сводка: [verification.json](evidence/d74/verification.json).

## Настоящий Firefox + API

Использован системный Firefox, Vite5277 и Django8277, независимая SQLite/media внутри выделенного QA-каталога. Перед seed/migrations/мутациями проверены разрешённые абсолютные пути. Все аккаунты/курсы синтетические; это не работа с реальным Course10. Задержки и 503 внесены локальным QA middleware; успешные запросы и 400 stale fingerprint обрабатывал настоящий Django.

- [Основной полный сценарий](evidence/d74/publication-results.json): **17/17 PASS**. Автор исправляет тест через правильную ссылку, Stay/Discard, подтверждения, fail/retry, duplicate, успешный POST+GET503, изменение title после заявки, отказ stale approval, reject/comment, новая заявка, approve и published на изолированном курсе. Отдельные проверки API: author approval403, чужой author read/request404, private/no-store.
- [Навигация и смена аккаунта](evidence/d74/navigation-results.json): **7/7 PASS**. Indexed Back Stay/Discard с одним confirm, неверный/неоднозначный lesson URL, author→student без доступа к publication API/модераторским действиям.
- [Pending review](evidence/d74/pending-review-results.json): **2/2 PASS**. Поля блокируются и объявляется сохранение; настоящий stale400 сохраняет комментарий, отображает одну ошибку.
- [Матрица](evidence/d74/layout-results.json): **144/144** рабочих областей без overflow/raw i18n keys: publication/reviews × шесть ширин1440/1024/900/768/390/320 × RU/KK/EN × light/dark × normal/root200%.
- Whole-page **140/144**: прежний общий footer при390px/RU/root200% расширяет страницу до404px в обоих экранах/темах. Ничего не скрыто clipping; исправление оболочки не включено.
- [Reduced motion](evidence/d74/reduced-results.json): реальный query=true,320px/KK/dark/root200, overflow рабочей области0, focus textarea. Новых анимаций нет.
- [Клавиатура](evidence/d74/keyboard.json): настоящий Tab переводит фокус к acknowledgement checkbox с solid outline.

Начальные browser-скрипты останавливали неверные селекторы/текстовые ожидания/ожидание course tabs на общей reviews-странице. Исправлен QA-код, затем цельный сценарий прошёл на свежей синтетической DB. Эти ошибки не считаются дефектами приложения или успешными шагами. История попыток: [attempts.json](evidence/d74/attempts.json).

Визуально просмотрены реальные снимки:

- [Publication desktop dark](evidence/d74/publication-1440-dark-normal.png)
- [Review320/dark/root200](evidence/d74/reviews-320-dark-text200.png)
- [Review controls KK/reduced](evidence/d74/review-reduced-320-kk-dark-text200.png)
- [Blocked author](evidence/d74/author-blocked-1440.png)
- [Stale pending](evidence/d74/author-stale.png)

Другие light/mobile кадры — в той же папке. Оценка ограничена просмотренными кадрами и измерениями; полный WCAG/contrast audit, screen reader, native browser zoom, Chromium и performance не заявляются. Темы в матрице менялись атрибутом существующих CSS tokens; D4 animation/persistence заново не тестировались. root200% не равняется нативному browser zoom.

## Независимые reviews

Реально выполнены native read-only `frontend_reviewer` и `security_reviewer`. Frontend reviewer выявил ready-copy после failed refresh; исправлено и повторно проверено без оставшихся конкретных блокеров. Security reviewer подтвердил контракт/права/no-store, новых обходов не выявил. Reviewers сами браузер/тесты не запускали. Основной агент выполнил интеграционные проверки. Отдельный D7.0 markdown не найден; использованы существующие S6, D7.1/D7.2/D7.3 отчёты и текущий код.

## Сохранность и ограничения

Снимок2929 перечисленных Git файлов сделан до редактирования. [preservation.json](evidence/d74/preservation.json) перечисляет все изменения и отсутствие пропавших исходных файлов. Рабочая SQLite игнорируется Git и не попала в начальное перечисление: её текущий hash сравнен с сохранённым verified D7.3 final record; совпадает. Settings hash сравнен с D7.4 initial snapshot; совпадает. Read-only SQL подтвердил Course8 published=true, Course10=false. Settings, рабочие данные, реальные media и certificate policies не менялись; индекс пуст, release ref ab28f5f сохранён. Тестовые процессы после проверки остановлены; QA-файлы не удалены.

Ограничения: URL selection не хранит черновики после подтверждённого discard/reload; draft только in-memory. Abort не отменяет уже принятый POST. Foreign/full-document Back/native tab close не перепроверялись. У backend нет per-lesson blocker details, поэтому неоднозначный переход остаётся общим. Не добавлены автоматические acknowledgements или действия на реальном курсе.

## Передача D7.5

D7.4 готов к ручной приёмке. Следующий этап запускать только отдельным поручением: интегрированный Studio regression на одном изолированном курсе с metadata→curriculum→assessment→review→publication, включая D7.2/D7.3 pending races и новый lesson-query Back. Не расширять server rules. Отдельно оставить shared-footer/root200 и расширенный accessibility audit для согласованного завершающего QA. D7.5, D8 и F сейчас не начаты.
