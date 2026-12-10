# D7.1 — Instructor Studio Dashboard UX

2026-12-02, Asia/Almaty. Ветка `design/d6-learning-profile`, HEAD `ab28f5f`.

## Состояние после перезагрузки

Ожидаемые branch/HEAD подтверждены. До изменений:28 modified tracked и70 untracked entries, index пуст. D6.1–D6.6 и D7.2a намеренно не закоммичены. Старые `/tmp/d66-resume` и `/tmp/d72a-qa` отсутствовали; их процессы/логи не считались доступными. Новый baseline содержит2139 file hashes, включая working SQLite и локальный config/settings.py. Рабочие данные не использовались для тестовых мутаций.

## Подтверждённые проблемы и решения

Dashboard показывал пять равноправных метрик, но pending counts не давали прямого действия; ниже повторялись крупные shortcut cards. Course list предоставлял только is_published: по нему нельзя узнавать статус заявки. Длинные названия конкурировали с метаданными в двухколоночной карточке.

Владелец подтвердил композицию: **доступные очереди → сводка курсов → список курсов**, без декоративного hero и новых метрик.

- Отдельный «Требует внимания» использует существующие `pending_submissions` и `pending_publications`.
- Проверка работ ведёт в существующую `/instructor/submissions`; экран по умолчанию фильтрует pending. Переход не даёт новых прав на оценивание.
- Только moderator получает `/instructor/reviews`. Автор видит число своих pending requests и текст ожидания модератора, без ложной кнопки разрешения заявки.
- `courses/published/drafts` сохранены в компактной сводке. Только nonnegative integers отображаются как реальные counts; missing/invalid не становятся нулями. Нет «всё обработано», пока оба queue counts неизвестны. Текущий backend возвращает оба; при частичном нестандартном payload показываются только доступные значения. Это не новая гарантия полноты backend.
- Enrollment count в dashboard API отсутствует: не выдуман. Существующий moderator-only переход в enrollment queue остался в навигации.
- Метрики и course resource остаются независимыми. Ошибка/загрузка одного не скрывает второй; retry вызывает только соответствующий resource.reload.
- Course rows: заголовок и описание над переносимыми метаданными, единая иерархия без lead card и декоративной нумерации. Длинные заголовки не обрезаются. Существующие Curriculum/Edit сохранены; добавлена ссылка Publication с названием курса в accessible label.
- Draft/published badges не переименованы в pending/rejected. Одно пояснение у списка draft курсов объясняет различие visibility и review-request status.
- Крупные дублирующиеся shortcuts заменены компактной навигацией. Используются существующие Obsidian/Frost/Aqua tokens; новый CSS ограничен Dashboard/collection. Плотные читаемые поверхности и существующий glass shell, без новых библиотек/эффектов.

Course metadata, curriculum, quizzes, assignment/review editors, publication form и D7.2a guards не изменялись. StudioNavigation JS и breakpoints не переписывались: новая матрица не подтвердила overflow, требующий такой правки.

## API и безопасность

Статический контракт: `studio/views.py DashboardView` → ровно5 метрик, `owned_courses` → свои курсы для автора/все для moderator. Course list возвращает `is_published`, не состояние публикационного запроса. Active author/admin/superuser определяется существующей identity; is_staff не считается самостоятельным разрешением. Сервер остаётся окончательной защитой queues/nested objects/review actions.

Backend, response schemas, cache headers, ownership, certificate/publication policies не менялись. `security_reviewer` подтвердил mapping и отсутствие нового security blocker; это read-only source review, не повторный penetration/authorization E2E.

## Проверки

Из frontend/:

```sh
node --test --test-isolation=none tests/studio-dashboard*.test.mjs tests/studio-shell-design.test.mjs tests/instructor-permissions.test.mjs tests/session-isolation.test.mjs
node --test --test-isolation=none tests/*.test.mjs
npm run lint
npm run build
```

Результаты: **80/80 focused**, **555/555 full**, lint/build PASS, `git diff --check` PASS. Новые12 regressions проверяют порядок, queue destinations/roles, actual course title, draft semantics, loading/partial failure/retry presentation, missing/invalid/zero counts и RU/KK/EN. Existing shell/permissions/session/D7.2a tests сохранены. Unit/SSR tests не выдаются за интерактивный browser run.

Django tests не запускались: backend не изменён. Нативный frontend_reviewer проверил JSX/CSS/i18n и scope без блокеров; нативный security_reviewer — API/role mapping без блокеров. Оба только читали, без собственных тестов/браузера/БД/правок. Impeccable context/layout/craft-floor использованы для operational hierarchy; новых design tokens нет.

## Настоящий Firefox: что именно проверено

Frontend-only QA specimen под `/tmp/d71-qa/`, Vite5271, системный Firefox143.0.3 с отдельными профилями и native WebDriver BiDi. Specimen импортирует настоящие Dashboard, CourseCollection, Navigation, production CSS и переводы. Синтетические role/resource props переключаются локально, retry меняет только fixture state. Никаких реальных аккаунтов, токенов, API мутаций, SQLite, медиа или production endpoints. Это **не новый Django-integrated/authenticated E2E**, и не воспроизведение всей оболочки App, фоновым canvas или API loader. Действительные endpoints/permissions подтверждены статически и существующими тестами, без ослабления проверок.

[159 browser records](evidence/d71/browser-results.json), всеPASS:

-144 сочетания: author/admin ×1440/1024/900/768/390/320 ×RU/KK/EN ×light/dark ×обычный/200% root text. Expanded navigation, длинный RU/KK-compatible title, фактическая видимость review link, отсутствие document overflow.
-12 дополнительных loading/empty/metrics-error/projects-error/retry checks для обеих ролей: доступная часть остаётся видимой, retry восстанавливает resource.
-3 keyboard assertions: видимый outline, Enter на queue action ведёт в реальный MemoryRouter destination, Escape закрывает nav и возвращает focus на toggle.

Отдельный временный Firefox profile с `ui.prefersReducedMotion=1`: [reduced result](evidence/d71/reduced.json) — media query true,320KKdark/root200%, scrollWidth308 при viewport320, entrance animations0. Пользовательский Firefox/global prefs не менялись. Это root text-size, не полный native browser zoom.

Первый Escape check ошибочно использовал script.click без focus на navigation toggle; Escape уходил в прежний queue link. После keyboard focus+Enter конечный сценарий прошёл, код навигации не менялся. Скриншоты пересняты после850ms стабилизации theme CSS, а не во время промежуточных цветов. Initial fixture startup не дал первого before capture; baseline below реконструирован из HEAD source blobs, чьи SHA-256 совпали с pre-edit snapshot. Imports перебазированы только в /tmp; рабочие файлы не откатывались.

## Визуальные доказательства

Одинаковые synthetic data/viewport/theme и раскрытая mobile navigation:

| | До: verified baseline components | После |
|---|---|---|
|1440light|[before](evidence/d71/before-1440-light.png)|[after](evidence/d71/after-1440-light.png)|
|390dark|[before](evidence/d71/before-390-dark.png)|[after](evidence/d71/after-390-dark.png)|

Представительные кадры просмотрены: очереди визуально выше курсов, связи действий ясны, названия переносятся; settled dark accents читаемы. Нет заявления полного WCAG/контраст/FPS/console аудита. Transparent materials зависят от реального фона; полный App/Django preview и manual visual acceptance остаются для D7.5/D8.

## Изменённые пути

- `frontend/src/components/instructor/StudioDashboard.jsx`
- `frontend/src/components/instructor/StudioCourseCollection.jsx`
- `frontend/src/components/instructor/studio-dashboard.css` — новый
- `frontend/tests/studio-dashboard-actions.test.mjs` — новый
- `frontend/src/i18n/locales/{ru,kk,en}.json`
- `docs/instructor-studio/d7-1-dashboard-ux.md` — этот отчёт
- `docs/instructor-studio/evidence/d71/` —4 PNG +2 JSON
- `docs/project-memory/{CURRENT_STATE,DECISIONS,ROADMAP}.md`

## Ограничения и следующие шаги

- Приёмка владельца обязательна; deployment/release branch и публикация не входят в этап.
- Полный authenticated dashboard с настоящим Django, Chromium, screen reader/native zoom и общий background/performance/contrast audit — последующая интегрированная проверка, не выдуманные результаты текущего fixture.
- Dashboard не знает конкретные stale/rejected requests по каждой карточке. Publication остаётся источником этих состояний. Более точная «следующая задача автора» потребует отдельного доказанного data contract, не догадок.
- Список на dashboard остаётся ограничен4 последними курсами в порядке API; ссылка «Все курсы» сохранена. Не выдумывается recency пользовательской работы.
- D7.2b рекомендуем ограничить course/curriculum readability и проверкой tablet/200% текста внутри редакторов, сохраняя S2.1–S4.1 и D7.2a; не включать quiz/review/publication redesign автоматически.

Рабочая SQLite/settings SHA-256 неизменны, ранее существовавшие материалы сохранены; временные QA процессы остановлены после завершения. Commit/staging/push не выполнялись.
