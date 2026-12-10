# D8.3 — доступность и проверка браузеров

Дата: 2026-12-08. Ветка `design/d6-learning-profile`, HEAD `ab28f5f`. Это ограниченная проверка WCAG 2.2 AA, **не заявление о полном соответствии**. D8.4/D8.5 и AI Tutor/RAG не выполнялись.

## Безопасность и методика

До работы: 45 modified tracked, 115 untracked записей `git status --short`, index пуст. Сохранены status, diff и SHA-256 inventory 7796 существовавших файлов в новой `.local-d83-qa-20261208/`. Исходные bytes изменённых файлов отдельно сохранены в `source-before/`.

Использован существующий Impeccable: context для App, audit, craft-floor непосредственно перед UI-правкой. Сохранено направление Obsidian/Frost/Aqua, исторический Amethyst не восстанавливался. Новые зависимости и конфигурация навыка не устанавливались.

Настоящие Django8283/Vite5283 и Firefox работали только с independently verified `.local-d83-qa-20261208/isolated.sqlite3`, `private/`, `public/`. База — SQLite backup API копия **синтетической D8.2 QA-базы**, а не рабочей. В ней только synthetic courses1–3. Login, media grants и черновики проверялись синтетическими аккаунтами; реальные пользователи и данные не использовались. Заявки, оценки, публикации и сертификаты не создавались.

## Инструменты и реальные ограничения

| Средство | Результат |
|---|---|
| Системный Firefox143, headless | Реальный frontend и API через WebDriver BiDi; native zoom через Marionette chrome-context той же WebDriver-сессии |
| Playwright MCP | Ожидает отсутствующий Firefox1578; не использован для результатов, ничего не установлено |
| Chromium | Исполняемый файл не найден в доступных стандартных путях/cache; cross-engine проверка заблокирована |
| Orca | Установлен, но нет доступного графического DISPLAY: `xdpyinfo` не открывает `:0`; реального screen-reader прогона нет |
| Контраст | PNG composited backdrop + computed foreground/font/opacity; sRGB relative luminance, WCAG thresholds4.5/3 |

DOM/SSR и keyboard automation не равны screen-reader тестированию. Нативные медиаконтролы и validation UI зависят от браузера; их полное озвучивание не установлено. Firefox software rendering не даёт оснований утверждать sustained FPS либо производительность пользовательского GPU.

## Подтверждённая проблема и исправление

**P2, WCAG1.4.3:** `HomeHero` → `.gl-hero-stages li` на светлом подвижном liquid backdrop. Исходный light `--v2-text-muted:#435B6D` давал4.462:1 на реальном pixel background `(187,208,222)`. При пяти повторных captures два значения были ниже4.5; диапазон4.462–4.604.

Минимальное исправление: только light semantic muted token в `frontend/src/styles/v2-tokens.css:114` → `#3B5365`. Dark theme, semantic statuses, glass materials, layout, behavior и API не менялись. DESIGN.md синхронизирован. После исправления пять повторных измерений дали **5.051–5.160:1**. Это запас для измеренных состояний, не доказательство всех кадров процедурной анимации.

Новый `frontend/tests/accessibility-contrast.test.mjs`: три регрессии проверяют реальный light token на трёх измеренных фонах; отдельно подтверждается, что прежний цвет не проходил самый тёмный sample. Это meaningful sampled regression, а не snapshot точного нового hex.

## Области аудита

28 DOM/contrast состояний — 14 маршрутов ×2 темы, RU, ширина1440:

| Область / компоненты | Наблюдение и границы |
|---|---|
| Главная, встроенный каталог, Header, Footer | Skip-link, named navigation/menu, настоящие ссылки; единственный подтверждённый contrast defect исправлен. Footer link/control semantics дополнительно проверены в runtime |
| Login/Register, AuthField | Связанные labels, describedby/ошибки, keyboard password visibility; required validation фокусирует username. Полное озвучивание ошибок AT не проверено |
| CourseDetail | Реальная программа/панель доступа; реальный draft authorization не менялся. Доступность всех образовательных формулировок не сертифицируется |
| LessonView/Sidebar/LessonMaterial | Компактная навигация и reflow сохранены; route-focus остаётся main. Закрытая inert/opacity0 навигация исключается из contrast findings |
| Protected video/audio/captions | Native controls, labelledby, subtitle track, play/seek проверены на synthetic media; полный keyboard/AT доступ ко всем внутренним browser media controls не заявляется |
| AIGuide | Named region/log, expanded/controls, Escape с возвратом фокуса; provider не вызывался. История/loading/error проверялись D6/D8.2 и regression suite |
| Quiz/AssignmentSubmission | Native radio/arrow, labelled file input, meaningful text/status/history; scoring/submission behavior не менялся, не отправлялись новые результаты |
| Profile/ProfileLearningSections | Real partial-data UI и native progress; обе темы/reflow. Account/session regression suite повторно прошла |
| StudioDashboard/CourseEditor/Curriculum | SaveStatus, labels/sections, shared inputs; Stay/Discard guard проверялся отдельно. Никакие поля не сохранялись |
| Assessment editors | Existing inputs/rubric/locked states сохранены. Логика оценки и backend constraints не менялись |
| Submissions/Publication | Feedback/rubric и реальный текст статусов, labels, describedby. Pending publication блокирует confirmations по существующему правилу; это не accessibility defect |
| Theme controls | Accessible name, keyboard focus и переключение проверены; D4 transition/persistence code не менялся |

В 28 sampled DOM состояниях: **0 полей без обнаружимого label/aria-name**, **0 duplicate IDs**, **0 broken aria-describedby**. Это структурная проверка, не полный accessibility-tree/AT аудит. Источник и readonly frontend review не подтвердили новых P1 дефектов.

676 видимых текстовых samples первоначального rendered contrast audit: одна подтверждённая проблема выше. Четыре предварительных ratio1.0 относились к opacity0 закрытой sidebar и корректно исключены. Замер охватывает видимый viewport, а не весь текст каждого длинного документа. Focus/status/control contrast дополнительно покрывается existing design token tests; каждая комбинация hover/error/disabled на каждом маршруте не замерялась вручную.

## Клавиатура и фокус

`keyboard-results.json`: девять actual keyboard-event assertions PASS:

1. Skip-link Enter → main.
2. Enter открывает именованный native modal меню.
3. Tab внутри открытого меню остаётся в modal.
4. Escape закрывает меню и возвращает focus к trigger.
5. Enter переключает password visibility/aria-pressed.
6. Tab переводит focus к password с видимым outline.
7. AI Escape закрывает панель и возвращает focus.
8. Native quiz radio реагирует на стрелку.
9. File picker достигается Tab и имеет label.

В дополнительном предварительном цикле12Tabs Firefox иногда переводил focus в browser chrome/body. Это не доказательство focus trap/доступа к background приложения. В том диагностическом цикле повторное открытие меню потребовало programmatic click; он **не выдаётся за полностью keyboard-only**. Отдельный чистый девятишаговый прогон выше прошёл без этой подмены. После перехода из меню в Login settled focus был `main-content`: source-risk восстановления старого trigger поверх нового route-focus не воспроизведён, Dialog не переписан.

Шесть дополнительных assertions PASS: required validation, theme/focus, Stay, Discard destination, unchanged saved title, publication checkbox. Проверка validation/theme/Studio guard/publication описана в `keyboard-extra.json`. Native confirm вызывается клавиатурой, ответ Stay/Discard задаётся WebDriver `handleUserPrompt`; это **не ручное keyboard-тестирование кнопок системного диалога**. Pending course3 сначала корректно не позволил переключить checkbox; для проверки доступного checkbox использован другой synthetic draft, без изменения pending-состояния.

## Настоящий zoom и responsive

`layout-matrix.json`: **216/216 состояний**, 12 маршрутов ×9 size/zoom settings ×2 темы, без document horizontal overflow (`scrollWidth <= clientWidth+1`). RU на основных размерах, EN768, KK320; это не полный Cartesian product каждого языка на каждом размере.

| Исходная viewport ширина | Firefox fullZoom | effective innerWidth | DPR | root font / CSS zoom |
|---|---:|---:|---:|---|
|1440/1024/900/768/390/320|100%|та же ширина|1|16px /1|
|1440|200%|720|2|16px /1|
|1440|400%|360|4|16px /1|
|1280|400%|320|4|16px /1|

Marionette устанавливал именно `browser.fullZoom`, BiDi использовался для того же browser session/DOM. Это **не** CSS zoom, root text scaling или deviceScaleFactor. Доказательства: `.local-d83-qa-20261208/native-base.mjs`, `matrix.mjs`, JSON и PNG. Screenshot на400% показывает уменьшенную CSS-height viewport; не следует считать его полным изображением длинной страницы. Root200% результаты D8.1/D8.2 остаются отдельной, другой методикой.

## Reduced motion, media и console

Отдельный Firefox-профиль с platform `prefers-reduced-motion:reduce`: при320px expanded AI имеет `animationName:none`, scroll/client308/308; Escape возвращает focus. Новый цвет не добавляет motion. Существующие D8.2 reduced SaveStatus/Notice/completion и D4 behavior не переписывались.

Synthetic media: настоящее protected video воспроизводилось, time продвинулся, seek менял позицию; WebVTT track `ru` включался `mode=showing`; audio загрузилось с controls. Включение и play/seek здесь выполнены browser media API, а не ручным выбором captions в native меню. Нет утверждения о человеческой оценке аудио/содержания субтитров.

Subscribed keyboard console содержит два Firefox chrome-resource CSP diagnostics; они не представлены как ошибка API приложения или как исправленная проблема. Reduced run console errors0. Geometry matrix не подписывалась на console events: её пустой array **не является доказательством отсутствия ошибок**. Прежний intermittent font download из D8.2 не объявляется исправленным.

## Проверки

Из `frontend/`, существующий Node24 NVM, без установки пакетов:

```sh
node --test tests/accessibility-contrast.test.mjs tests/design-foundations.test.mjs tests/upload-accessibility.test.mjs tests/motion-feedback.test.mjs tests/session-isolation.test.mjs
node --test tests/*.test.mjs
npm run lint
npm run build -- --outDir ../.local-d83-qa-20261208/dist
```

- Focused **84PASS/0FAIL**.
- Full **608PASS/0FAIL/0SKIP** (D8.2 baseline605 +3 новых).
- Lint **0errors**,4 existing warnings в `tests/browser/studio-dashboard-runtime.mjs`.
- Build PASS, existing main503.09kB/gzip150.13kB warning; chunk redesign относится к отдельной задаче.
- `PYTHONPATH="$PWD/.local-d83-qa-20261208:$PWD" DJANGO_SETTINGS_MODULE=qa_settings .venv/bin/python manage.py check`:0issues, только isolated settings.
- Backend API/model logic не менялась; отдельная Django suite в D8.3 не запускалась. Предыдущие backend результаты не объявляются повторно выполненными.
- `git diff --check` PASS; index пуст.

Независимые native roles `frontend_reviewer` и `security_reviewer` выполнили readonly review. Frontend follow-up подтвердил точечность token/test правки; тесты/браузер они не запускали. Security review не нашёл подтверждённого изменения boundaries; auth/session/private media code не менялся. Потенциальное отложенное объявление status внутри aria-busy предка требует настоящего AT, а не предположительного переписывания live regions.

## Файлы и доказательства

Изменены в D8.3 относительно сохранённого начала:

- `frontend/src/styles/v2-tokens.css` — один light secondary token.
- `DESIGN.md` — значения и уточнение contrast scope.
- `frontend/tests/accessibility-contrast.test.mjs` — новый sampled regression.
- `docs/design/D8_3_ACCESSIBILITY_QA.md` — этот отчёт.
- `docs/project-memory/CURRENT_STATE.md`.
- `docs/project-memory/DECISIONS.md`.

Скриншоты/метрики: `docs/design/screenshots/d83/`. В частности `baseline-home-light.png`, `after-home-light.png`, `stage-contrast-results.json`, `layout-matrix.json`, `layout-lesson-1280-zoom4-dark.png`, `layout-dashboard-320-zoom1-light.png`, `keyboard-results.json`, `keyboard-extra.json`, `media-footer-results.json`, `reduced-results.json`. Это isolated synthetic evidence; пароли/JWT не сохраняются в отчёт.

Локальные scripts/logs/browser profiles/backup/build: `.local-d83-qa-20261208/`, не предлагаются для Git. Все ранее существовавшие local artifacts сохранены. Итоговое `preservation.json`:7796 исходных paths проверены,0 missing, изменены только четыре явно разрешённых существующих файла (CSS,DESIGN,CURRENT_STATE,DECISIONS). Final status:47 modified tracked/119 untracked entries; index пуст. SQLite/settings SHA-256 и публикация8=true/10=false проверены readonly. Никаких staging/commit/push/branch operations. Созданные Django/Vite и оба Firefox-профиля остановлены.

## Итог и следующие проверки

Доступный D8.3 scope выполнен с одной минимальной P2 правкой. **Cross-engine/AT acceptance остаётся ограниченной**, полное WCAG AA соответствие не заявляется.

Перед окончательной accessibility приёмкой нужны: Firefox с доступным Orca/NVDA и рабочим desktop; Chromium в согласованном окружении; полный tab/Shift+Tab native media controls и confirm UI; реальные live announcements busy/error/history; ручная оценка всех alt/caption descriptions и статических/динамических contrast states. Screen-reader/font diagnostics не маскируются новыми UI слоями.

К D8.4 можно переходить после review владельца с этими явно открытыми проверками. D8.4 не начат; не устранялись bundle/FPS проблемы вне scope.
