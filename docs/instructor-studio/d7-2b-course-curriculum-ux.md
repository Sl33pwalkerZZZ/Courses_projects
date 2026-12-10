# D7.2b — Course/Curriculum Editor UX

Дата: 2026-12-02. Ветка `design/d6-learning-profile`, HEAD `ab28f5f`. Реализация завершена для review владельца; не является разрешением на D7.3 или публикацию. Без staging/commit/push.

## Границы и подтверждённые проблемы

Начальный статус: 31 modified tracked и 73 untracked entries, index пуст. Все предыдущие D6/D7.2a/D7.1 и локальные settings сохранены. Текущая визуальная система Obsidian/Frost/Aqua; историческое Amethyst в AGENTS не восстанавливается. Использован Impeccable: контекст/правила Operate и craft-floor, без новых зависимостей.

До изменений на обычном размере текста 1440/390/320 горизонтального overflow не наблюдалось. Подтверждены визуальная плотность вложенных панелей, чрезмерная высота контекста длинного курса, слабое выделение выбранного урока и отсутствие ясной иерархии label/filename/type в списке файлов. Сохранение, source_sections, ссылки heading→media, guards и атомарный paired move уже реализованы; повторная архитектура не вводилась.

Границы: CourseWorkspace отвечает за course/resource/Outlet; CourseForm — metadata; Curriculum — сортировка и выбранный LessonEditor; useLessonDraft — локальный snapshot/guard; LessonSections — source_sections/section_renames; LessonAttachmentManager — upload/placement; student attachmentLayout разрешает единственный video+VTT по after_section. Payload и backend не менялись.

## Что изменено

- Компактный course context и переносящиеся вкладки с доступными целями; metadata ограничены читаемой шириной. Основные поля и существующий dirty/saving/error status разделены, плотный непрозрачный material без дополнительного blur.
- Модули/уроки получили более ясную структуру, текущий урок выделен по существующему editing state. Сортировка и стрелки прежние; минимум 44px, мобильная перестройка заголовков и действий.
- Редактор урока имеет именованную region и live status: saving / есть изменения / нет несохранённых изменений. Последнее не обещает autosave. Submit использует существующий busy label; алгоритм сохранения не менялся.
- Секции и файлы разделены тонкими линиями; media type, реальный label и filename показаны отдельно. Сохраняются текущее размещение, linked WebVTT, unresolved anchors и standalone SRT. Пустой список имеет честное сообщение. Upload использует aria-busy.
- Полные новые studioEditors RU/KK/EN; казахские символы проверены в длинных заголовках. Видимый keyboard focus. Новые анимации/sticky панели не добавлялись.
- API не возвращает размер файла: размер не выдуман. У текущего editor API нет removal/replacement flow: фальшивых кнопок и подтверждений не добавлено.

## Точные пути реализации

1. `frontend/src/pages/instructor/CourseEditor.jsx` — только D7.2b classes/import поверх сохранённых D7.2a правок.
2. `frontend/src/pages/instructor/Curriculum.jsx` — selected/region/status/labels и wrapper classes; guards/save/reorder неизменны.
3. `frontend/src/components/instructor/LessonSections.jsx` — класс списка.
4. `frontend/src/components/instructor/LessonAttachmentManager.jsx` — представление файлов/empty/busy.
5. `frontend/src/pages/instructor/studio-editors.css` — новый scoped stylesheet, обе темы через существующие токены; WebKit/opaque fallback.
6. `frontend/src/i18n/locales/ru.json`
7. `frontend/src/i18n/locales/kk.json`
8. `frontend/src/i18n/locales/en.json`
9. `frontend/tests/studio-editor-ux.test.mjs` — 9 новых SSR assertions: order/context labels; actual file fields/pair/unresolved; plain lesson/empty upload, каждый RU/KK/EN.

Документация: этот отчёт, `docs/project-memory/{CURRENT_STATE,DECISIONS,ROADMAP}.md`, новые доказательства `evidence/d72b/`. Остальной общий git diff содержит предшествующие этапы, он не является перечнем новых правок D7.2b.

## Автоматические проверки

В `frontend/`, через существующий NVM Node24.21.0:

```sh
node --test --test-isolation=none tests/studio-*.test.mjs tests/instructor-studio.test.mjs tests/instructor-permissions.test.mjs tests/session-isolation.test.mjs
node --test --test-isolation=none tests/*.test.mjs
npm run lint
npm run build
```

Результаты: focused151/151 PASS; полный frontend564/564 PASS, 0 fail/skip; lint PASS; production build PASS. Включены existing metadata/lesson snapshot, failed/pending save, section/placement и session regression suites; assertions не ослаблялись. Backend API/контракты не менялись, новый Django regression run не требовался и не заявляется. `manage.py check` с изолированными settings PASS. `git diff --check` PASS; новые CSS/test проверены отдельно, index пуст. Краткие результаты: `evidence/d72b/verification-summary.json`.

## Настоящий браузер и изоляция

Firefox через native WebDriver BiDi, настоящий React/Vite5273 → Django8273. Свежая SQLite и private/public media/settings только `/tmp/d72b-resume/`; resolved paths проверены до migrate/seed. Синтетический author, один draft, 6 модулей/24 урока, длинные RU/KK titles; structured и plain lessons; video/audio/VTT и unresolved SRT. Ни один Course8/10/live record не использовался для записи. QA-only middleware давал контролируемые503/delay; приложение/backend не менялись.

Это НЕ component-only fixture и НЕ mock API. После восстановления fixture video/audio заменены на валидные локальные1s MP4/WAV в QA storage; никаких production media не затронуто. Это проверка размещения и subtitle track, не повторный длительный аудит protected playback.

- Матрица **144**: 2 экрана(metadata/curriculum с открытым lesson/sections/attachments) ×6 ширин1440/1024/900/768/390/320 ×2 темы ×3 языка ×normal/200% root text. **144/144 editor reflow checks PASS**, выбранный урок1, вложений4.
- **140/144 whole-page overflow PASS**. В4 случаях390px/RU/200% (оба экрана/темы) общий footer расширяет страницу до404px. Причина `studio-footer-about` и ссылка «Студия преподавателя». Тот же404px наблюдается при отключении нового D7.2b CSS: это существующая shared-shell проблема, не editor. Не маскировалась clipping, footer не переписывался. Отдельная задача/D8.
- Ранее в первом interaction attempt наблюдались PASS metadata native Stay/reopen, lesson Stay, module rename/background refresh и pending-rename restriction. Этот run затем прервался на слишком ранней проверке результата reload; он не объявляется полностью PASS (`initial-interaction-attempt.json`).
- Финальные UI runs: **13/13 assertions PASS** (`additional-results.json`, `final-states-results.json`, `retry-results.json`). Reopen metadata/sections; module rename/background reload сохраняет lesson draft; pending section rename блокирует moves; video+тот жеVTT перемещены на section2, standalone unresolved SRT сохранён; plain text и добавленный через UI раздел сохраняются после reopen.
- Реальный503 сохраняет lesson/metadata input и выводит role=alert; native Stay после отказа сохраняет текст, Discard открывает выбранный урок. Metadata delayed save не очищает newer edits. Начальный metadata GET503 показывает error/retry вместо пустой формы; contextual retry восстанавливает форму.
- Native keyboard Tab достигает подписанной reorder кнопки с visible focus. Длинная реальная ошибка reorder при320/200%: scroll308, editor overflow0. Замечание reviewer проверено, дополнительный CSS workaround не нужен.
- Student preview после переноса показывает video, WebVTT track и section2. Авторизация preview прежняя; это не реальный student-account completion flow.
- Отдельный Firefox reduced-motion profile: реальный media query=true,320/KK/dark/root200%, scroll308/editor overflow0 (`reduced-results.json`).

Технические ограничения доказательств: первоначальный `/tmp/d72b-qa` исчез во время продолжения; прежние before PNG и baseline-файл недоступны. Рабочий код сохранился, минимальный стенд создан заново. Восстановленные финальные screenshots/JSON сохранены в репозитории. `comparison-without-new-css-*` — **только реконструкция сравнения с отключённым новым stylesheet и текущим markup**, не оригинальные before screenshots. Не выдаём их за полный исходный UI. Исходные ordinary-width наблюдения и предыдущие D7.2a/D7.1 результаты не объявляются повторённым полным E2E.

В QA-скриптах исправлялись ожидание завершения фонового reload, селектор body textarea (вместо textarea добавления секции) и учёт уже перемещённых fixtures; приложение ради тестов не менялось. Invalid placeholder media первоначально не декодировались; после генерации валидной QA fixture paired track проверен успешно. Failed промежуточные проверки не объявляются PASS.

Не выполнены: Chromium, screen reader, true browser zoom (200% root text не равно native zoom), полный contrast/performance audit, полная upload/delete/replacement/authorization матрица, long-running video и полное Studio E2E. Новых dependency/install не было. Общий browser console audit не заявляется.

## Скриншоты

Все пути относительно `docs/instructor-studio/evidence/d72b/`:

- `after-edit-1440.png`, `after-edit-390.png` — metadata light desktop/dark mobile.
- `after-curriculum-1440.png`, `after-curriculum-390.png` — программа.
- `after-lesson-1440.png`, `after-lesson-390.png` — выбранный lesson/sections.
- `reorder-error-320-200.png`, `reduced-320-kk-200.png` — стресс-состояния.
- `comparison-without-new-css-{edit,curriculum}-{1440,390}.png` — ограниченное реконструированное сравнение, см. оговорку выше.

Представительные desktop metadata и mobile lesson кадры просмотрены визуально; типографика/поля остаются читаемыми. Это не ручная визуальная приёмка владельца.

## Независимый review и сохранность

Native `frontend_reviewer` выполнил read-only source review; блокеров нет. WebKit fallback и specificity caption исправлены. Длинный reorder error risk затем проверен в настоящем Firefox. Reviewer сам браузер/тесты не запускал и файлы не менял.

Рабочая SQLite/settings только хешировались, не направлялись в Django QA. Финальная сверка snapshot продолжения записана рядом с evidence; отсутствие изменения hash/потерь файлов подтверждается отдельно. Старый полный snapshot утрачен вместе с временным каталогом, поэтому не заявляется доступное побайтовое сравнение каждого файла со стартом всей сессии. Production media, release/master, курсы, сертификаты и credentials не менялись. Тестовые процессы остановлены после проверок.

## Рекомендация / ручная приёмка

D7.2b готов к review с отдельным shared-footer замечанием. Проверить: metadata → изменить поле → Stay; Save/reopen; curriculum → открыть длинный lesson → изменить текст → rename module (draft остаётся); section rename/save → move video с VTT → student preview. Проверить390/320 и обе темы. Не подтверждать publication и не менять рабочие курсы ради приёмки.

После отдельного одобрения: D7.3 — quiz/assignment authoring draft protection и review UX; D7.4 — publication UX; D7.5 — полная integrated acceptance. Ничего из этих этапов здесь не начато.
