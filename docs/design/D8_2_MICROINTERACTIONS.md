# D8.2 — Purposeful microinteractions

Дата: 2026-12-07. Реализован только согласованный D8.2; ожидается review владельца. D8.3–D8.5 и AI Tutor/RAG не начаты.

## 1. Git, контекст и безопасность

Ветка `design/d6-learning-profile`, HEAD `ab28f5f`; исходный index пуст,45 modified tracked /107 untracked status entries. D6/D7/D8.0/D8.1 остаются незакоммиченными. Начальная SHA-256 inventory6778 файлов сохранена в новой `.local-d82-qa-20261207/before.json`; перед изменением существующих UI файлов сохранены их исходные bytes. Рабочая SQLite/settings не использовались для mutating QA.

Прочитаны AGENTS, PRODUCT, DESIGN, project-memory, REDESIGN_ROADMAP, D8 baseline/MOTION_REFERENCES/D8.1, релевантные D6/D7 state/draft QA. Impeccable context успешно выполнен для StudioShared; использованы animate и craft-floor. Approved visual direction — Obsidian/Frost/Aqua, а не исторический Amethyst из root AGENTS. Никакие instructions/config/skill artifacts не переписывались.

D8.0 таблица подэтапов была предложением: актуальное задание владельца определяет D8.2 как microinteractions. Это не разрешение автоматически выполнять следующий пункт старой таблицы или менять нумерацию всей дорожной карты.

## 2. Исходная motion-архитектура и выбор

Существуют `motion/react`, global MotionConfig/reduced-motion subscription, CSS tokens120/180/260ms и easing, D4 View Transition lifecycle/fallback, procedural background и ASCII. Зависимости/package lock не менялись. D4/theme initialization, route keys, auth/session generations и lifecycle медиа не изменены.

[React Bits Micro](https://reactbits.dev/c/micro) и [DesignBookmark Motion](https://designbookmark.com/motion) просмотрены как референсы state marks и disclosure feedback. Код/ассеты не копировались; registry/install/Pro assets и новые библиотеки не использовались. Лицензионные ограничения/неопределённость snippets из `MOTION_REFERENCES.md` сохраняются и не были обойдены. Реализация собственная на существующих CSS/React/Lucide.

| Кандидат | Решение и польза | Что сознательно оставлено |
|---|---|---|
| Save state | Один общий статус четырёх редакторов; новое dirty не выглядит сохранённым | Existing action/draft hooks, acknowledgment, payload, errors, guards, locks |
| Expand/collapse | AI Guide получает короткий вход, понятнее связь с toggle | Sidebar уже использует Motion180ms + inert; native details/question map/Studio panels сохранены. Нет массовой height-анимации |
| Confirmed progress | В lesson completion частицы заменены одним коротким check acknowledgement + статусом | Native Profile/course progress и реальные проценты не переписаны; нет искусственного движения0→value на загрузке |
| Notifications | Существующий inline Notice получает короткое появление | Нет global toast framework, stacking, overlay, timers или auto-dismiss |

Бюджет: конечный state-mark scale .8→1/opacity за180ms; Notice opacity .65→1 за120ms; AI Guide opacity .65→1 и translateY -3px→0 за180ms; completion check за180ms. Используются существующие duration/ease tokens. Нет новых loops/rAF в production, animated blur/backdrop/shadow, layout-height transitions, задержек input или navigation. Default state видим без анимации.

## 3. Реальная проблема save feedback и исправление

До правок Firefox + реальный изолированный Django воспроизвели: статус «В сведениях о курсе есть несохранённые изменения» и старое «Успешно сохранено» одновременно. `before.json`, `before-save-dirty-success-conflict.png`. `useStudioAction.message` сохраняется после успеха; ввод меняет dirty baseline, но Notice продолжал показывать старое подтверждение.

Добавлены presentation-only `SaveStatus` и pure `studioSaveState`:

1. `busy` → saving;
2. текущая ошибка → error;
3. `dirty` → dirty, даже при предыдущем success;
4. подтверждённый `action.message` + clean → saved;
5. иначе neutral clean («нет несохранённых изменений»), а не новое утверждение о server save.

Иконка меняется только при смене состояния; повторные keystrokes в dirty не перезапускают эффект/текстовый статус. Начальный clean не анимируется. Обновления baseline и snapshot acknowledgment остаются прежними. Никакой новый таймер, optimistic-save, callback или state machine не добавлен.

Course metadata, lesson, quiz и assignment editor используют один компонент. Их дублирующие success Notice подавлены; настоящий подробный error Notice сохранён. SaveStatus имеет `role=status`, polite/atomic; при error `aria-live=off`, чтобы подробный существующий `role=alert` оставался единственным error-announcement. Ошибки не исчезают по времени, generic summary не заменяет validation detail. RU/KK/EN `studioFeedback.saved/notSaved`; начальные/dirty подписи переиспользованы.

## 4. AI Guide, focus и reflow

Изменён только CSS входа панели. Родитель AIGuide не размонтируется; history/question/request state, aria-expanded/controls, clear/cancel, input focus и Escape handler не менялись. Закрытие сразу удаляет панель и возвращает focus на toggle: нет задержки hidden/inert и недоступных закрытых controls.

Дополнительно реальная expanded-panel matrix выявила ранее скрытый крайний случай:320/RU/light/root200, scrollWidth321 при client308. Text-node Range показал предупреждение `p.ai-guide-note` со словом «конфиденциальные», right321.45; bbox контейнеров сам по себе причины не показывал. При отключении новой animation overflow сохранялся. В `.ai-guide-panel` добавлен локальный `overflow-wrap:anywhere`; после этого все216 cases прошли. Clipped sr-only legend Range не считался причиной page overflow. Evidence `overflow-diagnosis.json`, `overflow-texts.json`, `overflow-guide-before.png`.

Предварительный Escape test был исправлен: клавиша должна отправляться из сфокусированного panel control, где действует существующий handler, а не из body после программного submit/disable. Логика Escape приложения не переписывалась.

## 5. Подтверждённое завершение

`saveLessonCompletion` и его validation/active-request/session guards не изменены. Только после существующего server-confirmed результата включается `data-confirmed`, короткая check-анимация и текст в initially-empty polite live region. В load/reload completed state эффект не воспроизводится. При failure остаётся прежний alert/retry, success отсутствует. Quiz pass не считается lesson completion. Profile и progress API/проценты не менялись. Celebration component сохранён для остальных существующих пользователей; удалён только его вызов в LessonView.

## 6. Изолированная QA и actual browser evidence

Новая `.local-d82-qa-20261207/`: consistent SQLite backup API из прежней **синтетической D8.1** базы, не рабочей; скопированы только synthetic media. Resolved DATABASES/default, MEDIA_ROOT/private, PUBLIC_MEDIA_ROOT/public проверены и записаны в `isolation.json` **до login/mutations**; подтверждены только synthetic courses1–3. Django8282/Vite5282, proxy только к8282; отдельные Firefox profiles/BiDi9483 и9484. Настройки окружения находятся только в QA directory.

Все save/completion mutations выполнялись через настоящий Django API/UI для synthetic course3/lessons4,5. QA-only middleware может задержать ответ или вернуть503 на exact method/path. Для AI Guide заменён только внешний provider function; реальный Django authentication, access validation и API contract работают. Реальные внешние LLM вызовы и production accounts не использовались. При повторении сценария удалён только созданный текущим прогоном synthetic completion row из проверенной QA базы. Рабочая progress/history не затрагивалась.

### Итоговый Firefox run

**10 interaction assertions PASS** (`interactions.json`):

- course save: двойной click → один PATCH;
- ввод во время save остаётся dirty без stale success;
- настоящий503 сохраняет поля, показывает постоянный подробный alert;
- retry → подтверждённый clean/saved, один status;
- lesson, quiz и assignment save подтверждаются в своих редакторах;
- AI Guide: real auth API/synthetic provider answer, open focus, Escape focus restoration, history после reopen;
- failed completion → нет success;
- real completion → confirmed check/text, без particles;
- reload сохраняет completion без replay эффекта.

Пункты курса сгруппированы в первые3 assertions; итоговый список содержит10 записей. Полный исходник повторяемого opt-in: `frontend/tests/browser/microinteractions-runtime.mjs`. Повторный run использует уникальные новые значения; прежняя неизменная fixture-строка была исправлена, поскольку не проверяла newer-draft после первого запуска.

**216/216 rendered geometry checks PASS** (`matrix.json`): lesson с открытым AI Guide, metadata editor и assessment editor ×1440/1024/900/768/390/320 ×RU/KK/EN ×light/dark ×root100/200%. Никакого page overflow или raw studioFeedback keys. Native browser zoom не подменяется root text-size testing.

Отдельный actual reduced Firefox: SaveStatus/error Notice/confirmed completion имеют computed animationName `none`, текст подтверждения остаётся,320/root200 scrollWidth=308. `reduced-feedback.json`; reduced-motion действительно задан в отдельном профиле, а не объявлен по наличию CSS.

### Motion capture и независимые reviews

Штатный Impeccable motion-capture остановился: `No Chrome, Chromium, Edge, or Brave installation found`. Установка не выполнялась. Использован existing Firefox BiDi: `motion/normal` и `motion/reduced`, matching390/RU/dark/root200. В каждой папке report.json, boundary frames, open0/60/120/180ms PNG, filmstrip и локальный index.html scrubber.

Открытие дополнительно измерено bounded real rAF journal; PNG samples получены **управляемым CSS animation timeline**, не выдаются за real-time recording. Normal показывает небольшое смещение/opacity, reduced с первого sample полностью статичен. Оба сохраняют question draft и возвращают focus при close. Normal journal имел6 samples, reduced16 в ~300ms при разной параллельной нагрузке: это не сравнимый FPS benchmark и не доказательство sustained24/30/60FPS. Старые D3.2/background performance ограничения не объявляются решёнными.

Native `frontend_reviewer` `/root/d82_frontend`: bounded readonly source review, без blockers. Проверены начальный neutral clean, dirty-over-success, один подробный error alert, неизменность draft hooks/handlers, finite/no-preference motion. Тесты/browser он не запускал.

Запрошенный native `impeccable_motion_reviewer` недоступен (`unknown agent_type`). Вместо него fresh native `frontend_reviewer` `/root/d82_motion_fallback` выполнил отдельный readonly evidence review; он **не объявляется** shipped Impeccable role. По представленным кадрам AI Guide материальных blockers нет; другие эффекты проверены по source и state screenshots, без эквивалентных timed region sequences. Его вывод не является полной визуальной приёмкой всех motion или доказательством smoothness/AT behavior.

### Console

В полном run одна ошибка Firefox `downloadable font: download failed` для локального IBM Plex Mono. Причина одиночного события **не установлена**, не объявляется stale Vite или исправленным багом. После run три контролируемых reload/`document.fonts.load`/fetch проверки прошли: loaded=true, HTTP200,135580bytes, consoleErrors=[] (`font-recheck.json`). Исходник/бинарник шрифта не менялся. Expected503 — намеренные QA responses; Reduced Motion dev warning существующей Motion library ожидаем. Ошибки Firefox internal BiDi moduleCache в локальном engine log не выдаются за application console errors.

## 7. Проверки

Все команды из `frontend/`, существующий Node24.21.0 через NVM; dependencies не устанавливались:

```sh
node --test --test-isolation=none tests/motion-feedback.test.mjs tests/studio-course-draft.test.mjs tests/studio-assessment-draft.test.mjs tests/studio-draft.test.mjs tests/ai-guide.test.mjs tests/lesson-workspace.test.mjs
# 95 passed
node --test --test-isolation=none tests/motion-feedback.test.mjs tests/studio-course-draft.test.mjs tests/studio-assessment-draft.test.mjs tests/studio-draft.test.mjs tests/studio-editor-ux.test.mjs tests/studio-shell-design.test.mjs tests/studio-assignment-authoring.test.mjs tests/studio-quiz-authoring.test.mjs tests/assignment-submission.test.mjs tests/ai-guide.test.mjs tests/lesson-workspace.test.mjs tests/session-isolation.test.mjs
# 196 passed
node --test --test-isolation=none tests/*.test.mjs
# final605 passed,0failed,0skipped
npm run lint
npm run build -- --outDir ../.local-d82-qa-20261207/dist
```

Новые8 tests: priority/save states, RU/KK/EN semantics, course/quiz/assignment newer snapshot/retry, finite/reduced opt-in и completion gate. Существующие tests покрывают failed save, guards/navigation, stale responses, session switch/cancellation, AI Guide requests, uploads/media и independent completion. Browser regression дополняет, а не заменяет их. Full suite дважды запускался; итоговый605 — после последнего local wrap fix. Для существующих font tests разрешён запуск `fc-query`; assertions не ослаблялись.

Из корня:

```sh
PYTHONPATH=$PWD/.local-d82-qa-20261207:$PWD DJANGO_SETTINGS_MODULE=qa_settings .venv/bin/python manage.py check
git diff --check
```

Django check:0issues. Lint:0errors, прежние4 warnings только в `tests/browser/studio-dashboard-runtime.mjs`. Build PASS, прежний класс >500kB warning: main503.09kB/gzip150.13kB (D8.1:502.43/149.96). Не заявляется отсутствие bundle growth: добавлен небольшой shared feedback; unrelated chunk splitting не выполнялся. Backend tests не запускались, поскольку API/data contracts не менялись.

## 8. Точный D8.2 file inventory

Изменены существующие source files (10), относительно начала D8.2:

- `frontend/src/components/instructor/StudioShared.jsx`
- `frontend/src/pages/instructor/CourseEditor.jsx`
- `frontend/src/pages/instructor/Curriculum.jsx`
- `frontend/src/pages/instructor/Assessment.jsx`
- `frontend/src/components/learning/AIGuide.css`
- `frontend/src/pages/LessonView.jsx`
- `frontend/src/pages/LessonView.css`
- `frontend/src/i18n/locales/ru.json`
- `frontend/src/i18n/locales/kk.json`
- `frontend/src/i18n/locales/en.json`

Новые source/tests:

- `frontend/src/components/instructor/SaveStatus.jsx`
- `frontend/src/components/instructor/studio-feedback.css`
- `frontend/src/utils/studioSaveFeedback.js`
- `frontend/tests/motion-feedback.test.mjs`
- `frontend/tests/browser/microinteractions-runtime.mjs`

Документация/evidence:

- `docs/design/D8_2_MICROINTERACTIONS.md`
- `docs/project-memory/CURRENT_STATE.md`
- `docs/project-memory/DECISIONS.md`
- `docs/design/screenshots/d82/` — actual Firefox PNG/JSON, normal/reduced controlled samples и filmstrips.

Только локальные QA files: новая `.local-d82-qa-20261207/` содержит synthetic DB/media/settings, scripts, logs, source-before, browser profiles и build; они не предлагаются для Git. Полный git diff включает старые D6/D7/D8.1 и не является diff только этого этапа.

## 9. Приёмка и остаточные ограничения

- Готово к owner review в заявленном scope. Нет автоматического перехода к D8.3.
- Рекомендуется отдельно согласовать следующий scope с учётом изменённой владельцем нумерации: реальные screen-reader/live-region announcements, native200% zoom, при необходимости Chromium и sustained background performance. Ничего из этого не заявлено выполненным в D8.2.
- Полная визуальная приёмка timed motion всех save/Notice/completion регионов остаётся владельцу; представлены state-sequence evidence и AI Guide timed samples, без общей претензии на smoothness.
- Не проводился новый полный D6/D7 mutating E2E; их regression suites сохранены и прошли. Защищённые media/source/auth компоненты не менялись. Production data и certificate issuance не использовались.

## 10. Финальная сохранность

Повторная SHA-256 сверка6778 прежних файлов после всех проверок: missing0; изменены только10 перечисленных application files и2 project-memory файла. Остальные6766 сохранили bytes, включая прежние D6/D7/D8.1 материалы, protected media, backups и локальные QA assets. `db.sqlite3` и `config/settings.py` совпали с начальными hash; read-only publication check: Course8=True, Course10=False. Подробные hash намеренно оставлены только в `.local-d82-qa-20261207/preservation.json`.

Итог:45 modified tracked,115 untracked status entries; index пуст; branch/HEAD прежние. Staging/commit/push/switch/reset/restore/clean/stash/merge не выполнялись. Финальные `git diff --check` и cached check PASS. Все четыре созданных QA-порта8282/5282/9483/9484 закрыты; собственные серверы остановлены. Старые локальные файлы, архивы и другие процессы не удалялись.
