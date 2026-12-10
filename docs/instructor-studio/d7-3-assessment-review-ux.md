# D7.3 — безопасные редакторы оценивания и проверка работ

Дата: 2026-12-03. Ветка `design/d6-learning-profile`, HEAD `ab28f5f`. Все изменения остаются незакоммиченными; D7.4 не начат.

## Подтверждённая причина и исправление

В настоящем Firefox с изолированным Django смена выбранного урока уничтожала локальные инструкции теста и описание задания. Переход между вкладками тоже не имел защиты. Оригинальные снимки до исправления находились в утраченном `/tmp`; восстановленное описание наблюдений — [recovered-pre-fix.json](evidence/d73/recovered-pre-fix.json). Снимки после исправления не выдаются за before/after.

Переиспользован существующий `useStudioDraftGuard`: одна область `StudioDraftScope` собирает dirty/saving всех форм, предоставляет одно подтверждение Stay/Discard для маршрутов, Browser Back и локального выбора урока, а также beforeunload. Подтверждение не дублируется. Черновики остаются только в памяти, не записываются автоматически.

Редакторы хранят нормализованный baseline только редактируемых полей. Ошибка сохраняет ввод; ответ сохранения обновляет baseline, но не затирает более новые изменения. Поля теста/задания доступны во время сохранения, повторный POST блокируется синхронно. Создание теста не меняет ключ редактора при появлении ID. Подтверждённый ответ сохраняет редактор при сбое последующего GET; 401/403/404 не маскируются. Для нового задания более новый ввод остаётся черновиком следующего создания, а не считается сохранённым в только что созданном задании.

Сохранены серверные ограничения тестов, истории попыток и правильных ответов. У Assignment нет отдельного заголовка: используется description. Четыре критерия неизменны. API не возвращает отдельный флаг блокировки задания с работами: интерфейс объясняет ограничение, сервер остаётся окончательной проверкой.

## Проверка работ

- Одна ошибка API — один Notice/alert вместо двух.
- Видны ID отправки, наличие следующей версии, исторические четыре оценки и общий результат; порядковый номер версии не выдумывается.
- Во время финального review поля блокируются: введённый после решения текст не может исчезнуть.
- 409 объясняет конфликт revision; автоматической повторной отправки нет.
- Фильтр статуса использует существующие URL search params и одно подтверждение. Stay сохраняет фильтр и ввод; Discard действительно сбрасывает черновик.
- Обновление списка сохраняет другие карточки и их ввод. Успешный ответ решения применяется только к уже полученной авторизованной строке с тем же ID и строго более новой revision; последующий сбой GET не возвращает старые pending-кнопки. Ответ reopen/draft не подменяет строку этим механизмом.
- Роли, запрет self-review, downloads, ownership, оценки integer 0–25, итоговая оценка и API не изменены.

## Точные файлы D7.3

Изменены:

- `frontend/src/pages/instructor/Assessment.jsx`
- `frontend/src/pages/instructor/Submissions.jsx`
- `frontend/src/components/instructor/useStudio.js` — добавлен только errorStatus.
- `frontend/src/i18n/locales/ru.json`, `kk.json`, `en.json` — studioAssessment.
- `frontend/tests/assignment-review.test.mjs`

Добавлены:

- `frontend/src/components/instructor/StudioDraftScope.jsx`
- `frontend/src/components/instructor/studioDraftContext.js`
- `frontend/src/components/instructor/useAssessmentDraft.js`
- `frontend/src/utils/studioAssessmentDraft.js`
- `frontend/src/pages/instructor/studio-assessments.css`
- `frontend/tests/studio-assessment-draft.test.mjs`
- `frontend/tests/browser/studio-assessment-runtime.mjs`
- Этот отчёт и `docs/instructor-studio/evidence/d73/`.

Обновлены `docs/project-memory/{CURRENT_STATE,DECISIONS,ROADMAP}.md`. Прочие изменения рабочего дерева относятся к предыдущим этапам. `.local-d73-qa-20261203/` — исключительно локальное синтетическое окружение, не набор файлов для Git: там DB, media, профили, логи и тестовые учётные данные.

## Выполненные команды

Из `frontend/`:

```sh
node --test --test-isolation=none tests/studio-assessment-draft.test.mjs tests/studio-quiz-authoring.test.mjs tests/studio-assignment-authoring.test.mjs tests/assignment-review.test.mjs tests/studio-draft.test.mjs tests/studio-course-draft.test.mjs tests/session-isolation.test.mjs
node --test --test-isolation=none tests/*.test.mjs
npm run lint
npm run build
```

Результаты: focused **107/107**, full **583/583**, lint exit 0 (четыре ранее существовавших предупреждения в `tests/browser/studio-dashboard-runtime.mjs`), production build PASS.

Из корня с явно изолированными настройками:

```sh
PYTHONPATH="$PWD/.local-d73-qa-20261203:$PWD" DJANGO_SETTINGS_MODULE=qa_settings .venv/bin/python manage.py test studio.tests studio.test_assignment_reviews quizzes.tests progress.test_assignment_submissions progress.test_selection_maps --noinput --verbosity 1
PYTHONPATH="$PWD/.local-d73-qa-20261203:$PWD" DJANGO_SETTINGS_MODULE=qa_settings .venv/bin/python manage.py check
git diff --check
```

Django: **108/108**, system check PASS. Тестовая БД in-memory, media отдельно от рабочих. Сводка журналов: [verification.json](evidence/d73/verification.json).

## Настоящий браузер, не mock API

Firefox через WebDriver BiDi, Vite и настоящий отдельный Django. Перед мутациями проверялись разрешённые абсолютные SQLite/media пути внутри выделенного QA-каталога. Все пользователи и материалы синтетические. Инъекция 503/задержки использована для ошибок сети; revision-conflict вызван реальным изменением revision в изолированной БД. Успешные сохранения, оценивание и downloads выполнял настоящий API.

- [Цельный сценарий](evidence/d73/flows-results.json): **28/28 PASS** — уроки/вкладки, Stay/Discard, сохранение/ошибка/гонка, duplicate guard, первый save и GET503, locks, review409, reject/approve, история, авторизованный файл и logout во время запроса.
- [Клавиатура и сессии](evidence/d73/keyboard-session-results.json): **5/5 PASS**, восстановление фокуса, Tab/outline, индексированный Browser Back, beforeunload event, другой аккаунт не видит private editor.
- [Успешный review + GET503](evidence/d73/review-refresh-error.json): PASS; API подтвердил approved, повторные review-кнопки исчезли.
- [Матрица](evidence/d73/layout-results.json): **144/144** редакторских состояний без overflow — два экрана × 1440/1024/900/768/390/320 × RU/KK/EN × light/dark × обычный/200% root text.
- Вся страница: **140/144** без overflow. При 390px, RU, root200 существующий общий footer расширяет страницу до 404px (оба экрана/темы). Редакторы сами не переполняются; overflow не скрывается. Shared shell не переделывался.
- [Reduced motion](evidence/d73/reduced-results.json): фактический media query включён; 320px/KK/dark/root200, четыре критерия доступны, редактор без overflow.

Репрезентативные снимки, просмотренные визуально:

- [Тест/задание desktop dark](evidence/d73/assessment-1440-dark-normal.png)
- [Проверка mobile light](evidence/d73/submissions-390-light-normal.png)
- [Проверка 320px, 200% dark](evidence/d73/submissions-320-dark-text200.png)
- [Рубрика KK reduced motion](evidence/d73/rubric-reduced-320-kk-dark-text200.png)

Полные снимки других размеров находятся в той же папке. `flows-first-attempt.json` сохранён честно: первоначальная проверка ожидала DOM слишком рано после изменения URL; ожидание исправлено, затем полный прогон на свежей синтетической БД прошёл. Continuation повторяет часть сценариев и не прибавляется к 28.

## Независимые проверки и границы

Реально работали native `frontend_reviewer` и `security_reviewer` в read-only режиме. Frontend reviewer выявил двойное подтверждение фильтра и риск первого save при GET503; исправления перепроверены без оставшихся блокеров. Security reviewer проверил существующие серверные ограничения и локальное подтверждение review: новых обходов авторизации не найдено. Браузер запускал основной агент; browser_qa agent не заявляется.

Не проверялись Chromium, screen reader, нативный browser zoom, реальное закрытие вкладки и внешний/неиндексированный history Back; 200% означает размер корневого текста, а beforeunload — cancelable event. Abort не откатывает уже принятый сервером POST. Reopen UI отдельно не проходился заново. Перезапуск/выход с подтверждением уничтожает in-memory draft по существующим правилам.

Сохранность после восстановления окружения зафиксирована в [preservation.json](evidence/d73/preservation.json). Первичный /tmp snapshot утрачен; он не выдаётся за доступное доказательство. Working SQLite и settings совпадают с сохранённым снимком после восстановления. Единственный удалённый промежуточный файл — созданный в этой задаче `useAssessmentDraft.jsx`, разделённый на три модуля для Fast Refresh. Пользовательские файлы не удалялись. Рабочие курсы/публикация/сертификаты не менялись, мутации направлялись только в изолированную среду.

## Приёмка и следующий этап

D7.3 готов к ручной приёмке с указанными ограничениями общей оболочки. Быстрая проверка: изменить тест → другой урок → Stay → сохранить; изменить во время POST → убедиться в unsaved; повторить описание задания; заполнить rubric → перейти на другую вкладку → Stay; проверить одну ошибку и revision conflict.

D7.4 начинать только отдельным поручением: уточнить утверждённый scope, затем проверить следующий Studio workflow; отдельно спланировать shared-footer reflow при увеличенном тексте. Новые модели оценивания, публикация и сертификаты сюда не включены.
