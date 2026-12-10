# D7.5 — интегрированная приёмка Instructor Studio

Дата: 2026-12-04. Ветка `design/d6-learning-profile`, HEAD `ab28f5f`.
Это проверка накопленных D6/D7, не начало D8. Данные результатов синтетические.

## Безопасность и среда

Начальный и финальный Git index пуст. Финальный `git status --short`:40 tracked worktree modifications и98 untracked entries (директории считаются как entries), большинство — ранее накопленные D6/D7 и локальные материалы. Все прежние tracked/untracked изменения сохранены, включая локальный `config/settings.py`. Новые локальные QA-материалы — `.local-d75-qa-20261204/`; они содержат тестовые настройки и не предназначены для Git. Начальный snapshot — `before.json`, результаты сверки — `preservation.json` в этом каталоге.

До миграций/seed проверены resolved paths: DATABASE `.local-d75-qa-20261204/isolated.sqlite3`, MEDIA_ROOT `.local-d75-qa-20261204/private`, PUBLIC_MEDIA_ROOT `.local-d75-qa-20261204/public`, settings `qa_settings`. Все пути внутри новой QA-директории, не рабочей БД/media. Django 8279, Vite 5279; настоящий Firefox через WebDriver BiDi 9280, отдельный reduced-motion Firefox 9281. Внешние браузеры и зависимости не устанавливались. Секреты/пароли/токены не включены в отчёт/evidence.

Синтетические роли: author, другой author, admin, student, другой student, staff-only. Курс 1, два модуля, три урока и разделы созданы через UI. Для применимого source-review gate отдельно seeded синтетический CourseImport; для исходного quiz blocker — пустой синтетический тест. Второй тест и итоговый проект созданы через UI. Курс 2 создан через UI для regression нового курса. Курс 3 — отдельный seeded long-text visual fixture; он не считается доказательством создания программы через UI.

Ошибки/задержки имитировались локальным middleware; успешные операции идут в настоящий API и ORM. Revision-conflict тест действительно увеличивал revision синтетической записи перед проверяемым POST. Ни одна мутация не направлялась в рабочую SQLite.

## Два подтверждённых блокера и минимальные исправления

1. **Новый курс:** заполнить title/description → уйти на Dashboard. До исправления prompt отсутствовал, возврат показывал пустые поля. Guard защищал только существующий `initial.id`. Теперь new-course draft участвует в общем guard. При POST поля нового курса заморожены; успешный результат сначала принимает baseline, затем parent effect переводит к curriculum без ложного discard-dialog.
2. **Урок, pending save:** изменить title → сохранить с задержкой → вернуть title к исходному → уйти в другую вкладку. `dirty` уже false, но сервер ещё принимает прежний snapshot. Теперь guard учитывает `dirty || action.busy`, как другие редакторы. Stay сохраняет новый ввод; старый response не объявляет его сохранённым.

Оба воспроизведены до исправления и повторно проверены после в Firefox. Визуальный дизайн/API/серверные права не менялись. Pure regression проверяет нормализацию первого course baseline; opt-in browser regression проверяет реальные prompts и pending гонки. Ни одна проверка не отключена ради прохождения.

## Реальные UI-сценарии

| Область | Результат и доказательство |
|---|---|
| Создание курса/программы | PASS: курс, 2 модуля, 3 урока, 2 раздела через UI; order down/up, сохранение/reopen |
| Metadata/lesson guards | PASS: новый курс Stay/Discard, один prompt, clean redirect; failed save, pending/newer edits, duplicate PATCH, local lesson selection |
| Quiz | PASS: создать второй тест, варианты/ключ/70%, reopen; failed/delayed save, новый ввод, duplicate PUT, Back/Stay; до попытки student API не содержит is_correct |
| Assignment | PASS: создать final_media_project, описание/reopen, четыре fixed 0–25 критерия; failed/delayed save не стирает новый ввод |
| Media | PASS: оригинальные синтетические MP4/VTT/WAV/SRT; failed upload сохраняет файл/поля, retry; video+VTT атомарно перенесены, heading Start/Practice→Application, reopen и student preview с тем же track. Standalone SRT сохранён |
| Enrollment | PASS: студент запросил доступ, до одобрения 403; admin одобрил через UI |
| Submission | PASS: saved instructions совпадают у студента; text+test file; error сохраняет ввод; pending fieldset disabled/aria-busy; duplicate submit предотвращён |
| Review | PASS: настоящий revision conflict → один alert и сохранённый feedback; instructor отверг v1 с комментарием; student отправил v2; instructor одобрил [24,23,23,22] =92/100; student видит обе версии и locked approved; файлы имеют разные записи |
| Dashboard | PASS: фактический pending count и queue link; независимые GET errors summary/collection с contextual retry |
| Publication | PASS: checklist, acknowledgements, context/fallback, request failure, duplicate prevention, accepted POST+GET503 остаётся pending; stale fingerprint не одобряется; admin reject с feedback, повторный request+approve публикует только синтетический курс |

В [evidence/d75](evidence/d75/) сохранены авторские, assessment, publication, student/review JSON и скриншоты. Проверки выполнены несколькими последовательными скриптами и continuation, а не одним непрерывным green запуском. `before-results.json` содержит подтверждение дефектов ДО исправления. `author-continuation-results.json` сохраняет один преждевременный false (проверка rename до завершения refresh); persisted rename подтверждён последующим `media-reopen-results.json`. Были исправлены селекторы/тайминги QA-helper и настройка принятия native confirm — это не новые дефекты приложения.

### Границы покрытия draft-сценариев

Свежий D7.5 browser прогон проверил logout/account switch отдельно для metadata, lesson, quiz и assignment: чужой author получает ошибку доступа без прежнего private draft. Tab/local lesson/Back, Stay/Discard и pending гонки проверялись направленно (см. отдельные JSON), не полным декартовым произведением каждого действия с каждым редактором. Остальная защита опирается также на существующие D7.2a/b/D7.3 regression и текущие 175/590 тестов. Pending logout одновременно с write для всех четырёх форм заново не воспроизводился; явное истечение JWT в UI и полноценный keyboard-only путь всей публикации не прогонялись. Это ограничение покрытия, а не заявление об обнаруженном дефекте.

## Публикация: настоящие семь gates

`studio/services.py::requirements`: непустые title, description; программа с уроком и без пустых модулей; образовательный текст у каждого урока; хотя бы один quiz и валидность ВСЕХ quizzes; source review для import, если требуется; assessment acknowledgement. Советы не заменяют gates. Два невалидных quiz дают честный общий переход, один — exact lesson. Pending заявка сама курс НЕ публикует. Только admin, актуальный fingerprint и повторная проверка gates разрешают approve; reject требует комментарий. Author/чужой author не могут одобрить. Сертификат не является новым gate и не включался.

## Безопасность и независимые review

Нативные `frontend_reviewer` и `security_reviewer` выполнили ограниченные read-only review, без своих мутаций. Первый выявил два вышеописанных guard gap и повторно проверил исправления; дополнительных блокеров не нашёл. Второй не выявил подтверждённого security blocker.

Дополнительный isolated APIClient: staff-only403, student403, чужой author404, все с private/no-store (`security-extra.json`). Это отдельная проверка реальных DRF permissions с force_authenticate, не проверка JWT login.

Настоящие browser/API: другой author не читает/не отправляет чужой курс; author approve запрещён; stale admin approve запрещён; чужой student не получает lesson/file/submission/playback grant; private/no-store сохранён. Django regression дополнительно покрывает staff-only, self-review, review revision, assessment editing locks, owned files, JWT/session и отозванные playback grants. Не следует приписывать эти unit/API tests полноценному ручному UI-прогону каждой роли.

Quiz keys скрыты до попытки; контракт допускает раскрытие ответов после собственной попытки, включая неудачную. Это не новая утечка и правила не менялись. SQLite row-lock нагрузочная конкуренция не доказана браузерным последовательным сценарием.

## Медиа

Синтетический 2s MP4: реальные decoded frames 8→60, currentTime дошёл до 2.021s, videoWidth320, error=null. Range HTTP206, VTT cue реально загрузился и track выбирается. WAV: отдельный ограниченный `play()` resolved, пять отсчётов за10s: 0,0,1.46,1.836,2s, error=null, в конце paused. Старт задержан в headless среде; причина задержки не установлена, отзывчивость реального аудиовыхода этим не доказана. Первые короткие headless samples имели time0; они не считались успешным playback. Аудио не проходило человеческую проверку на слух. Проверялся синтетический материал, не девять production-видео курса 10.

## Браузерная матрица и accessibility

Настоящий Firefox+React+i18n+API: **864/864 рабочих состояний PASS** =12 экранов ×6 ширин (1440/1024/900/768/390/320) ×2 темы ×RU/KK/EN ×обычный/200% root text. 12 экранов: author dashboard, collection, metadata, curriculum, lesson, attachments, quiz, assignment, submissions, publication, admin dashboard, admin review. Для каждой страницы ожидался конкретный готовый компонент, не просто отсутствие loading. `layout-results.json` содержит present/width/theme/lang/text200/scroll/raw/unnamed/overflow. Темы задавались существующими tokens, это не повторная приёмка D4 theme-transition.

Рабочие области:0 overflow,0 сырых проверяемых i18n keys,0 полей без label/aria label в этом DOM-scanner. Вся страница **840/864** без overflow;24 случая390/RU/root200 (12экранов×2темы) расширяют document до404px. Виноваты `.studio-footer-about` и footer navigation/link «Студия преподавателя», right403.85px (`footer.json`, `Footer.jsx`/`liquid-surfaces.css`); в Studio content overflow0. Не скрывали clipping. Это известный shared-shell дефект для D8, не блокирует заполнение форм.

Реальные Enter/Escape mobile Studio disclosure: closed=true,focusRestored=true,outline=solid (`keyboard.json`). В runtime log одно сообщение downloadable-font failure IBM Plex Mono со status2152398850; иных JS console errors матрица не записала. Повторно этот же файл вернул200/135580bytes, document.fonts.load вернул1Face, FontFace.status=loaded/check=true (`font-recheck.json`). Постоянный отказ не воспроизведён; точная причина первого сообщения не установлена. Ошибки503 в начале — намеренный injection independent Dashboard tests; журнал запросов сохраняет только method/path, не токены. Полный browser network/console audit всех предыдущих workflow phases не заявляется.

Reduced-motion query действительно true в отдельном Firefox, 320/KK/dark/root200: editor overflow0, input focus и solid outline. Native Ctrl+ zoom был попыткой, но фактические innerWidth/DPR не изменились; **native zoom NOT TESTED**, его нельзя приравнивать к root text sizing. Screen reader и полноценное WCAG-соответствие **NOT TESTED**. Проверки полей ищут accessible labels; это не полный accessibility audit. При scrollIntoView на 320/root200 shared sticky header может перекрывать верхний заголовок; поля доступны дальнейшим скроллом, оставить D8 для обзора общего shell.

## Автоматические проверки

Команды из `frontend/` (существующий NVM Node24):

```sh
node --test --test-isolation=none tests/studio-*.test.mjs tests/instructor-studio.test.mjs tests/instructor-permissions.test.mjs tests/session-isolation.test.mjs
node --test --test-isolation=none tests/*.test.mjs
npm run lint
npm run build
```

Focused **175/175 PASS**, full **590/590 PASS**. Full suite потребовал исполнения за пределами sandbox из-за имеющейся fontconfig/`fc-query` проверки; результаты не имитировались. Lint exit0: **4 прежних warning** только `tests/browser/studio-dashboard-runtime.mjs`, новых warning нет. Production build PASS; index chunk 501.04kB/gzip149.47kB, прежний >500kB warning.

```sh
PYTHONPATH="$PWD/.local-d75-qa-20261204:$PWD" DJANGO_SETTINGS_MODULE=qa_settings .venv/bin/python manage.py test studio quizzes.tests progress.test_assignment_submissions progress.test_selection_maps courses.test_attachments courses.test_video --noinput --verbosity 2
PYTHONPATH="$PWD/.local-d75-qa-20261204:$PWD" DJANGO_SETTINGS_MODULE=qa_settings .venv/bin/python manage.py check
git diff --check
```

Django **194/194 PASS**, isolated in-memory test DB, system check PASS. Первый sandbox-run завис на streaming и прерван, не считается успешным; повторный разрешённый run завершился 194/194 за25.890s. Точная причина зависания первого запуска не установлена. Новых production backend изменений нет.

## Ограниченный performance review

Настоящий dev warm Dashboard до готовых counts+cards ~4590ms. До готовности 5 API requests (me1/dashboard2/courses2 в React StrictMode), за следующие2s новых нет. Бесконечных refresh/retry не наблюдалось. Это не production benchmark, не sustained FPS замер и не разрешение на отключение StrictMode. Полноценный CPU/GPU/assistive-tech cross-browser review — D8.

## Точный scope D7.5

Изменены относительно начала этого прохода:

- `frontend/src/pages/instructor/CourseEditor.jsx` — new-course guard + последовательный success redirect.
- `frontend/src/pages/instructor/Curriculum.jsx` — lesson pending guard.
- `frontend/tests/studio-course-draft.test.mjs` — first-create baseline regression.
- `frontend/tests/browser/studio-integrated-runtime.mjs` — новый opt-in regression с обязательной isolated/local конфигурацией, реальные API/browser (не автозапуск against dev DB).
- Этот отчёт, `docs/project-memory/CURRENT_STATE.md`, `docs/project-memory/DECISIONS.md`.
- `docs/instructor-studio/evidence/d75/*` — синтетические JSON/PNG evidence.
- `.local-d75-qa-20261204/*` — исключительно локальные QA settings/DB/media/profiles/scripts/logs/snapshot, не staging candidate.

Все остальные dirty/untracked пути относятся к предыдущим этапам. Новых migrations/API/locales/CSS/media edits нет.

## Итог и передача D8

**Рекомендация: D7 можно передать владельцу на ручную приёмку с перечисленными D8 замечаниями.** Подтверждённых незакрытых D7 workflow/security blockers не осталось. Это рекомендация, не автоматическое утверждение дизайна/публикации.

| Статус | Область |
|---|---|
| PASS | Основной author→publication/admin и student→revision/review workflow; два исправленных guard; backend permissions/regression; 864 рабочих состояний; reduced-motion и mobile disclosure |
| FAIL, non-blocking D8 | Общий footer390RU/root200 —24 состояния всей страницы; shared sticky header перекрывает верх при программном scrollIntoView |
| BLOCKED | Нет обязательной операции с необходимостью менять рабочие данные или устанавливать пакеты |
| NOT TESTED / ограничено | Native zoom, screen reader, Chromium в этом проходе, полный keyboard-only workflow, явная JWT expiry в UI, весь cross-product pending logout для четырёх форм, нагрузочная SQLite concurrency, человеческая аудиопроверка |

Read-only финальная SQLite: integrity ok, foreign_key_check0, Course8 published=true,Course10=false. SHA256 db.sqlite3 `08c1a5333e96a28a5ffae7290666dedcf2a417c9a20042937cb0ed0292566491`; settings `51f5bee5eab4ae1202fe5dbd813e3d22de43389bf228f71a85d51f748c1f3bac` — совпадают со стартом. Начальный snapshot3665 файлов: отсутствующих0, изменения только перечисленных D7.5 source/test и memory. Ignored working media не входили в этот полный hash snapshot; побайтовую сверку всех реальных media не заявляем. Пути всех тестовых записей/генерации ограничены QA media; реальные медиа не открывались на запись. Branch/HEAD/index сохранены, Git действий записи не было.

Для D8: общий footer и sticky header на узком экране/root200; native zoom и screen reader; Chromium cross-browser; реальные аудиовыход/субъективная проверка; повторное upload после success сохраняет выбранный файл и может создать дубль (UX, без удаления failed draft); production bundle/performance. Не переоткрывать бизнес-правила публикации/оценивания без отдельного решения. Никакой реальной публикации/выдачи сертификата не выполнялось. Тестовые Django, Vite и оба Firefox остановлены; проверка TCP подтвердила закрытие8279/5279/9280/9281. Локальные артефакты сохраняются.

## Репрезентативные скриншоты

- [Desktop curriculum](evidence/d75/curriculum-media-1440.png) — действительные разделы и редактор.
- [Mobile Dashboard light](evidence/d75/dashboard-390-light-normal.png).
- [320px/root200 metadata dark](evidence/d75/metadata-320-dark-text200.png) — длинное название переносится.
- [Assignment320/root200](evidence/d75/assignment-320-dark-text200.png).
- [Student history detail](evidence/d75/student-history-detail-1440.png) — обе версии, feedback и rubric. Обеим синтетическим версиям намеренно введены одинаковые scores92: rejection не является автоматическим pass по баллам.
- [Shared footer390/root200](evidence/d75/shared-footer-390-ru-text200.png).

Полный перечень evidence paths и SHA256: [evidence-inventory.json](evidence/d75/evidence-inventory.json). Скриншоты просмотрены, но не считаются ручным одобрением владельцем.
