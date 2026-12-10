# D8.1 — Responsive reflow и доступность загрузок

Дата: 2026-12-07. Этап завершён технически; визуальная приёмка владельцем ожидается. D8.2–D8.5 не начаты.

## Состояние и границы

Ветка `design/d6-learning-profile`, HEAD `ab28f5f`, index пуст. Начальное состояние: 40 modified tracked файлов, 102 untracked status entries (директория не равна одному файлу). Накопленные D6/D7/D8.0 не сбрасывались. `config/settings.py` уже был изменён владельцем до этапа; его содержимое не редактировалось. Применён Impeccable: context и adapt/craft guidance, без установки зависимостей и изменения skill configuration. Историческая Amethyst-формулировка AGENTS не переопределяет текущий Obsidian/Frost/Aqua.

Изменены только frontend reflow, HTML-связи upload-инструкций, переводы и проверки. API, payload, лимиты, MIME/extension validation, draft guards, submission lifecycle, playback, authorization и бизнес-правила не менялись. Backend-тесты upload contracts не требовались: контракт не изменён.

## Воспроизведение и точные причины

Новая серия BEFORE сделана до правок в полном приложении с реальными i18n/theme providers и Firefox143.0.3. При `document.documentElement.style.fontSize='200%'`:

- Главная, RU/dark/390: `documentElement.scrollWidth=459`, viewport390. У `.gl-hero-heading` flex-item minimum `auto`, а `h1` имеет крупный rem-based minimum и длинные русские слова. Отсутствовал аварийный перенос. Grid-колонки `.gl-hero`, `.gl-workflow`, `.gl-closing` использовали `fr` с автоматическим min-content minimum; в workflow дополнительно `32px 1fr`. DOM offenders, font/min-width/grid measurements сохранены в `screenshots/d81/before.json`.
- Footer Studio, RU/dark/390: scrollWidth404. Две мобильные `1fr` колонки не могли сжать min-content длинных ссылок. Кроме того, у ссылок сохранялся фиксированный `line-height:22px` при увеличенном шрифте28px: строки могли визуально пересекаться. Исправление требовало не только убрать page overflow, но и восстановить нормальную высоту строк.
- Upload-инструкции находились визуально рядом с полем, но у student file input не было `aria-describedby`. Shared Studio `Field` не назначал hint ID; `Input` не связывал hint с полем. На Studio attachment/image и DOCX экранах ограничения не были представлены единым доступным описанием.

### Минимальные исправления

- `HomeHero.css`: активные grid columns используют `minmax(0,…)`; heading/copy допускают shrink, текст — `overflow-wrap:anywhere`. Для copy сохранён прежний desktop measure: `max-width:min(42ch,100%)`. Это поправлено по независимому review; композиция и размер шрифтов не уменьшены.
- `graphite-landing.css`: нулевой minimum для workflow/closing columns, включая мобильный single-column; нулевой minimum для текстовых детей и перенос длинных слов.
- `liquid-surfaces.css`: footer columns/children допускают shrink, ссылки ограничены шириной колонки, `line-height:1.5`, long labels переносятся. Прежние breakpoint, 44px minimum links, порядок и destinations сохранены.
- Не применялись `body overflow-x:hidden`, font-size reduction, clipping, изменение ASCII/motion или новый footer redesign.

## Измерения BEFORE → AFTER

Firefox занимает12px под вертикальную полосу прокрутки: значение378 при viewport390 — нормальная ширина layout viewport, не скрытие контента.

| Экран | Условие (RU) | До: scrollWidth | После: scrollWidth / clientWidth |
|---|---|---:|---:|
| Главная |390 / dark / root200%|459|378 /378|
| Главная |320 / light / root200%|455|308 /308|
| Studio overview/footer |390 / dark / root200%|404|378 /378|
| Studio overview/footer |320 / light / root200%|308|308 /308|
| Главная и Studio |1440 / обе темы / root100%|1428|1428 /1428|

Финальная матрица: **432/432 geometry cases без page overflow** — по72 на главную с каталогом, Course detail `/courses/d75`, Studio overview, student lesson5 с двумя формами, Studio curriculum с раскрытым lesson4 и DOCX-import. IDs/slug относятся только к синтетической fixture. Отдельного `/courses` каталога в приложении нет; каталог расположен на главной.

Для каждого экрана:1440/1024/900/768/390/320 ×RU/KK/EN ×light/dark ×root100/200%. Проверены реальные scrollWidth/clientWidth, bounding boxes footer links и upload controls. Footer links остаются в viewport и имеют height≥44px. Результаты: `screenshots/d81/matrix.json` (288 строк), `upload-matrix.json` (144 строки). В предварительном helper был ошибочный CourseDetail selector; окончательный прогон ожидает `article.course-overview`, а не generic main/loading/404.

## Семантика загрузок

1. Student assignment: существующие правила получили `${useId}-file-rules`; input ссылается на них через `aria-describedby`. Клиентские file errors добавляют `${useId}-error` и `aria-invalid=true`; сам alert остаётся `role=alert`. Network/409/general errors не объявляются ошибкой выбора файла.
2. Shared `Field` выдаёт стабильный instance-scoped hint ID; `Input` объединяет его с переданными descriptions без потери существующих ID и без дубликатов. Label→input связь сохранена.
3. Studio attachment/image и DOCX поля используют локализованные инструкции RU/KK/EN. DOCX сохраняет ссылку и на прежнее preview-only предупреждение. Лимиты взяты из действительных validators: audio20MiB, subtitles1MiB, image5MiB/16Mpx, DOCX10MiB. MP4 cap зависит от server configuration и не захардкожен. Студенческие правила5 файлов/10MiB документы и изображения/50MiB MP4/100MiB total не менялись.

**Реальный Firefox, 8 interaction assertions PASS** (`upload-runtime.json`):

- две свежие student формы имеют уникальные input IDs, label и непустые разрешимые descriptions RU/KK/EN;
- keyboard Tab оставляет корректный focus в документе;
- неподдерживаемый HTML связывает input с реальным error alert и правилами;
- допустимый TXT снимает file-invalid, выбор и удаление работают;
- pending имеет aria-busy и блокирует fieldset/повторную отправку;
- настоящий изолированный Django503 сохраняет текст и выбранный файл; network error не превращается в file-invalid;
- реальные Studio attachment/image поля имеют корректные локализованные descriptions;
- DOCX поле имеет два descriptions: rules и preview warning.

Это проверка DOM-семантики, labels/description references и keyboard actions, **не реальное чтение экранным диктором**. Native file picker отображает английские системные подписи в этой Firefox/headless среде; это не untranslated application key.

## Изолированный браузерный стенд

Новая `.local-d81-qa-20261207/`, settings `qa_settings`; SQLite `isolated.sqlite3`, MEDIA_ROOT `private/`, PUBLIC_MEDIA_ROOT `public/` внутри неё. Resolved пути проверены **до mutations** и зафиксированы в `isolation.json`. SQLite backup API копирует прежнюю синтетическую D7.5 QA, не рабочую базу; media скопированы только синтетические. Дополнительно созданы два синтетических assignment для уникальности ID. Настоящие учащиеся/курсы не использованы.

Django8281, Vite5281 с proxy только к8281, Firefox BiDi9481 с новым профилем. QA-only middleware задерживает и возвращает503 только для assignment submission POST при локальном marker; в код приложения не добавлялся. Никакая отправка студента не создана этим POST. Credentials/tokens не включены в evidence/report/source regression.

Сохраняемый regression: `frontend/tests/browser/reflow-accessibility-runtime.mjs`. Требует opt-in `AI_COURSES_ISOLATED_QA=1`, loopback ORIGIN/BIDI, проверенный CONTROL_DIR/isolation.json, OUTPUT и синтетические credentials из env. Default проверяет все432 cases; continuation `AI_COURSES_QA_UPLOAD_MATRIX_ONLY=1` повторяет interactions и144 upload cases. Фактический запуск состоял из288 +144; результаты сохраняются отдельно. Это не mock API.

В отдельном Firefox9482 reduced-motion профиле реально подтверждён `matchMedia(...reduce).matches=true`, статический ASCII fallback, `transform:none`, отсутствие overflow390/root200 и рабочая catalog anchor. `reduced.json` и `after-reduced-390-dark-200.png`. Системные performance/FPS benchmarks и native browser zoom не проводились; root scaling не выдаётся за zoom.

## Команды и результаты

Из `frontend/` с существующим Node24.21.0 через NVM PATH:

```sh
node --test --test-isolation=none tests/graphite-landing.test.mjs tests/assignment-submission.test.mjs tests/upload-accessibility.test.mjs
# initial focused:33 passed
node --test --test-isolation=none tests/graphite-landing.test.mjs tests/assignment-submission.test.mjs tests/upload-accessibility.test.mjs tests/lesson-workspace.test.mjs tests/lesson-attachments.test.mjs tests/lesson-video.test.mjs tests/studio-attachment-placement.test.mjs tests/studio-editor-ux.test.mjs tests/session-isolation.test.mjs
# broadened focused:162 passed
node --test --test-isolation=none tests/*.test.mjs
# full:597 passed,0 failed,0 skipped
npm run lint
npm run build -- --outDir ../.local-d81-qa-20261207/dist
node --check tests/browser/reflow-accessibility-runtime.mjs
```

Полный suite сначала встретил sandbox EPERM на существующем `fc-query` font test; повторён с разрешением запуска утилиты и реально прошёл597/597. Assertions не ослаблялись. Добавлены7 unit/SSR cases:3 student association/errors и4 shared/Studio/RU/KK/EN. Browser regression дополняет их реальной geometry, а не только CSS-source assertions.

Из корня:

```sh
PYTHONPATH=$PWD/.local-d81-qa-20261207:$PWD DJANGO_SETTINGS_MODULE=qa_settings .venv/bin/python manage.py check
git diff --check
```

Django check:0 issues; whitespace:PASS. Lint:0 errors, прежние4 warnings только `tests/browser/studio-dashboard-runtime.mjs` (unused helper/expression,2 escapes), новых warnings нет. Build:PASS, прежний класс warning chunk>500kB (теперь502.43kB/gzip149.96kB). Размер ранее501.04/gzip149.47; unrelated chunk optimization не выполнялась.

## Независимое review

Native `frontend_reviewer` `/root/d81_frontend` выполнил bounded read-only source/diff review, без edits/tests/DB/browser. Проверены translations vs validators, labels/hint/error associations, отсутствие изменений payload/lifecycle/guards/auth. Один supported concern о desktop42ch устранён. Функциональных/security blockers reviewer не обнаружил. Browser/test evidence выше получено основным агентом, не reviewer.

## Точные D8.1 файлы

Application source (11):

- `frontend/src/components/HomeHero.css`
- `frontend/src/styles/graphite-landing.css`
- `frontend/src/styles/liquid-surfaces.css`
- `frontend/src/components/learning/AssignmentSubmission.jsx`
- `frontend/src/components/instructor/StudioShared.jsx`
- `frontend/src/components/instructor/LessonAttachmentManager.jsx`
- `frontend/src/pages/instructor/Curriculum.jsx`
- `frontend/src/pages/instructor/WordImport.jsx`
- `frontend/src/i18n/locales/ru.json`
- `frontend/src/i18n/locales/kk.json`
- `frontend/src/i18n/locales/en.json`

Tests/documentation:

- `frontend/tests/assignment-submission.test.mjs` (добавлены проверки, существующие D6 не заменены)
- `frontend/tests/upload-accessibility.test.mjs` (новый)
- `frontend/tests/browser/reflow-accessibility-runtime.mjs` (новый opt-in)
- `docs/design/D8_1_REFLOW_ACCESSIBILITY.md` (этот отчёт)
- `docs/project-memory/CURRENT_STATE.md`
- `docs/project-memory/DECISIONS.md`
- `docs/design/screenshots/d81/` (before/after PNG, geometry и interactions JSON)

Локальные scripts/logs/settings/profile/build/DB/assets находятся только в новой QA директории и не предлагаются для Git.

## Before/after evidence и ограничения

Directory: `docs/design/screenshots/d81/`. До и после одинаковые реальные Firefox viewport/locale/theme/root text settings; фон/ASCII может отличаться по фазе естественной анимации.

- `before-home-390-dark-text200.png` → `after-home-390-dark-200.png`
- `before-home-320-light-text200.png` → `after-home-320-light-200.png`
- `before-studio-390-dark-text200.png` → `after-studio-footer-390-dark-200.png`
- `before-studio-320-light-text200.png` → `after-studio-footer-320-light-200.png`
- `before-home-1440-light-normal.png` → `after-home-1440-light-100.png` (dark также имеется)
- `after-studio-uploads-320-light-200.png`, `after-word-upload-390-dark-200.png`, lesson/course и footer PNG.

Изображения390/root200 и320/root200 проверены визуально: слова теперь при необходимости переносятся внутри слова, контент остаётся доступен вертикальным чтением; footer строки не перекрывают друг друга. Desktop композиция сохранена, включая42ch copy. Native picker может сокращать собственную системную строку имени файла; выбранные student файлы по-прежнему показаны отдельным списком.

Не заявляются Chromium, screen-reader announcement, нативный200% browser zoom, sustained FPS, полный повтор D6/D7 mutating E2E и реальный Course10 browser run. Существующие protected-media/session tests прошли в frontend suite; D8.1 не меняет их реализацию. Окончательная визуальная приёмка владельца остаётся обязательной. После неё можно отдельно согласовать D8.2; в этом этапе он не запускался.

## Финальная сохранность

Повторная SHA-256 сверка5875 исходных файлов после QA: отсутствующих0; изменены только11 D8.1 application files, дополненный assignment test и2 project-memory файла (14 всего). Остальные5861, включая прежние D6/D7 исходники, production media, backups и локальные QA материалы, сохранили байты. `db.sqlite3` и `config/settings.py` совпадают с начальными hash; значения намеренно не дублируются в публичном отчёте. Read-only запрос publication: Course8=True, Course10=False. Полный локальный результат: `.local-d81-qa-20261207/preservation.json`.

Итоговый статус:45 modified tracked,107 untracked status entries; index пуст, branch/HEAD прежние. Git operations staging/commit/push/reset/clean/stash/switch не выполнялись. Финальные `git diff --check` и `git diff --cached --check` PASS. Созданные Django/Vite и оба Firefox остановлены; ранее существовавшие процессы и файлы не удалялись.
