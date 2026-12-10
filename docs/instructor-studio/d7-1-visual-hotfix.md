# D7.1 Visual Hotfix — Dashboard

2026-12-02. Ветка `design/d6-learning-profile`, HEAD `ab28f5f`. Без staging/commit/push. Сохранены D6, D7.2a, D7.1, D7.2b.

## Диагноз локализации — что известно точно

Во всех исходных RU/KK/EN уже есть `studioDashboard.attention`, `noPending`, `statusHint`. Дубликатов корневого studioDashboard нет. Actual `src/i18n/index.js` импортирует JSON синхронно в default namespace `translation`; компоненты используют тот же useTranslation. Дополнительных runtime remove/replaceResourceBundle в приложении не найдено.

**Полное приложение до правок**, Firefox + настоящий изолированный Django, показывает корректные русские строки, raw-key regex возвращает null. Это не отдельный I18nextProvider с вручную подготовленным словарём. Доказательство `evidence/d71-hotfix/before-runtime.json` и before screenshot.

Прямой read-only запрос указанного владельцем `http://localhost:5173/src/i18n/locales/ru.json` завершился connection refused, HTTP000: прежний сервер недоступен. Поэтому точная причина увиденных владельцем raw keys **не установлена**. Нет оснований объявлять missing keys, namespace или nesting причиной. Устаревший JS/runtime или другой процесс — только гипотеза. Не внесён ненужный re-init/HMR workaround, не добавлены hardcoded русские строки в JSX.

После правок реальные DOM-проверки вновь подтвердили отсутствие raw keys во всех RU/KK/EN. Добавлены actual-bootstrap SSR regression и отдельный mounted browser regression. Исторический инцидент нельзя считать причинно закрытым только на основании свежего runtime: если ключи повторятся у владельца, сохранить Network response module/URL и browser runtime resource bundle до reload; проверить, что Vite запущен из данного frontend. Не передавать JWT/пароли в отчёт. После сохранения диагностики можно перезапустить только свой dev server и сделать hard reload.

## CSS-причина и исправление

`studio-command.css` задаёт strip padding24px0, margin-bottom48, dt margin-bottom16 и dd line-height1. `studio-glass.css` уточняет padding20px24, gap16, dt14px/margin-bottom10, dd34px и mobile two-column layout. D7.1 `studio-dashboard.css` более специфичным правилом `.studio-course-counts` задавал **padding:0**, сохраняя border strip. Реальные computed values до исправления: parent padding0, labelTop1px, valueBottom~1px — цифры и подписи прижаты к границам, как на screenshot владельца.

Dashboard теперь владеет полным strip spacing: padding20px24, gap20; dt margin0/line-height1.5/.875rem, dd line-height1.2/1.75rem. Явная колонка label/value; <=600px — строки с переносом, промежутками и разделителями. Нет фиксированной высоты, уменьшения root font или clipping. Runtime min label gap21px, value gap~17px.

Добавлена именованная section и локализованный heading «Сводка курсов»; margin28/36 и последовательная иерархия отделяют очереди от статистики и коллекции. Порядок queues→summary→collection, реальные counts, ссылки, roles/permissions, независимые resource/error states не изменены. Общие instructor.css/studio-command.css/studio-glass.css просмотрены, но не изменены. Нет новой визуальной концепции или библиотек.

## Файлы этого hotfix

- `frontend/src/components/instructor/StudioDashboard.jsx` — section/heading для summary.
- `frontend/src/components/instructor/studio-dashboard.css` — scoped strip spacing/type/reflow.
- `frontend/src/i18n/locales/{ru,kk,en}.json` — только новый summary heading; прежние три перевода сохранены.
- `frontend/tests/studio-dashboard-i18n.test.mjs` —3 SSR regressions с настоящим application bootstrap, без ручного словаря. Проверяются literal localized content, отсутствие raw keys, порядок секций. Это SSR, не browser mount.
- `frontend/tests/browser/studio-dashboard-runtime.mjs` — opt-in реальный Firefox BiDi regression: actual App/Django, DOM raw keys, геометрия,60 сочетаний, focus/screenshots. Для запуска обязательны явно заданные `AI_COURSES_ISOLATED_QA=1`, `AI_COURSES_QA_ORIGIN`, `AI_COURSES_QA_BIDI`, `AI_COURSES_QA_USER`, `AI_COURSES_QA_PASSWORD`; optional `AI_COURSES_QA_OUTPUT`. Только loopback URLs. Перед запуском отдельно проверить isolated SQLite/media. Команда из frontend: `node tests/browser/studio-dashboard-runtime.mjs`. Credentials не сохраняются в evidence.
- `docs/project-memory/CURRENT_STATE.md`, этот отчёт и `evidence/d71-hotfix/`.

Это инкрементальные правки поверх прежнего незакоммиченного дерева; общий git diff включает другие этапы.

## Проверки

В frontend через существующий Node24/NVM:

```sh
node --test --test-isolation=none tests/studio-dashboard*.test.mjs tests/studio-shell.test.mjs tests/instructor-studio.test.mjs tests/instructor-permissions.test.mjs
node --test --test-isolation=none tests/*.test.mjs
npm run lint
npm run build
```

Focused **37/37 PASS**, full **567/567 PASS**, fail/skip0; lint/build PASS. `git diff --check` PASS, новые файлы отдельно проверены на whitespace. Backend не менялся, Django tests не запускались и не заявляются. Нативный frontend_reviewer сделал read-only source/CSS/i18n review без блокеров; сам тесты/браузер не запускал.

Изолированный synthetic author,10courses/1published/9drafts, длинные RU/KK названия. Свежая SQLite/private/public media `/tmp/d71-hotfix/`, resolved paths проверены до migrate/seed. Synthetic course с ID8 не является рабочим Course8: база совершенно отдельная, живые данные не копировались и не менялись.

Настоящий Firefox/App с actual i18n, Vite5274→Django8274:

- 5widths1440/1024/768/390/320 ×3locales ×2themes ×normal/200% root text = **60/60 Dashboard PASS**.
- Raw `studioDashboard.*` в видимом DOM отсутствуют во всех60. Нет Dashboard overflow, long titles и статистика помещаются. Labels/values не пересекают border.
- Tab достигает следующей подписанной ссылки; outline solid. Порядок секций сохранён.
- **Whole-page58/60**: общий footer390/RU/root200% в обеих темах по-прежнему расширяет страницу до404px. Это известное D7.2b shared-shell замечание, не исправлялось в данном hotfix. Проверка Dashboard не маскирует эту отдельную проблему.
- Повторно запущен именно сохранённый `tests/browser/studio-dashboard-runtime.mjs`:60cases,0Dashboard failures.

Ограничения: root text200% не native browser zoom; screen reader, Chromium, полный contrast/performance audit и текущий runtime владельца5173 не проверены. Полный enrollment/student E2E не повторялся. Ни один рабочий аккаунт не использован.

## Реальные screenshots

Относительно `docs/instructor-studio/evidence/d71-hotfix/`:

- `before-1440-ru-dark.png` — настоящий исходный Dashboard, padding0; переводы уже разрешаются.
- `after-1440-ru-dark.png`, `after-1440-ru-light.png`.
- `after-390-ru-dark.png`, `after-390-ru-light.png`.
- `after-320-ru-dark.png`, `after-320-ru-light.png`.
- `before-runtime.json`, `runtime-results.json`, `verification.json`, `preservation.json`.

Before/after1440dark просмотрены визуально; сохранены полноценные кадры того же синтетического курса/реальных counts. Нет утверждения, что before воспроизводит исторические raw keys владельца.

## Сохранность и итог

Рабочая SQLite/config/settings.py только хешированы до/после, совпадение записано в preservation.json. Все исходно записанные tracked/untracked файлы проверены на отсутствие потерь и изменения вне hotfix allowlist. Release ref/master не изменялись; index пуст. Рабочие Course8/10, publication, certificate policies, media не менялись. Собственные тестовые процессы остановлены, временные файлы не удалялись.

Layout hotfix готов к review. Текущая интегрированная локализация подтверждена; точная причина старого raw-key инцидента остаётся открытой до проверки владельческого runtime. D7.3 не начат.
