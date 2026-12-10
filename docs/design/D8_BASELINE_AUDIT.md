# D8.0 — Platform UI/UX baseline audit

Дата: 2026-12-04. Анализ и изолированная QA, **без исправления приложения**. D8.1–D8.5 ниже — предложения, не выполненная работа.

## 1. Git и действительное состояние

Ветка `design/d6-learning-profile`, HEAD `ab28f5f` (`fix: secure release configuration and deployment handoff`), index пуст. На старте40 modified tracked файлов и98 untracked status entries; directory entry не равно одному файлу. Полный список сохранён в `.local-d80-qa-20261204/status-before.txt`, начальные SHA256 — `before.json`. Не сбрасывались и не переносились накопленные D6/D7, настройки, production assets или архивы. В частности `config/settings.py` уже был локально изменён до этого аудита.

Предыдущие **590 frontend /194 Django PASS** — результаты D7.5, не новый запуск этих suites в D8.0. D6 и D7 технически завершены, owner visual acceptance остаётся открытой. D5 также имеет отдельную визуальную приёмку; датированные фразы старых DESIGN/ROADMAP «D6/D7 не начаты» не отменяют новые отчёты. Root AGENTS всё ещё содержит историческую Amethyst-формулировку; для этого задания приоритет имеет явно заданный Obsidian/Frost/Aqua. Инструкции не переписывались.

## 2. Среда и границы

Новая QA-директория `.local-d80-qa-20261204/`, settings `qa_settings`; SQLite `isolated.sqlite3`, private media `private/`, public media `public/` внутри неё. Resolved пути напечатаны/проверены до запусков. SQLite создана SQLite backup API **из синтетической D7.5 QA**, не из рабочей базы. Скопированы только её синтетические media; отсутствовавший public root создан пустым. Настоящие курсы/ученики в fixture не импортировались. Synthetic courses1–3; все защищённые route IDs ниже относятся только к ним.

Django `127.0.0.1:8280`, Vite `127.0.0.1:5280`, proxy только к8280. Firefox143.0.3 headless через WebDriver BiDi9380 и отдельный reduced-motion профиль9381. Тестовые настройки, синтетические credentials, DB, browser profiles и build находятся только в локальной QA-папке, не являются предлагаемыми Git sources. В отчётах/evidence нет JWT/секретов.

Playwright MCP доступен, но browser_navigate вернул missing executable `firefox-1578`; не устанавливался. Использован установленный системный Firefox. Chromium executable в проверенных стандартных путях/cache не найден — **NOT VERIFIED**, не обещание, что его не существует на всей машине. Orca48.1/AT-SPI установлен, но текущая команда не имела валидного display, дала Wnck warning. Полноценная screen-reader сессия не проводилась; не считать пакет или accessibility DOM проверкой Orca.

Никаких реальных learner writes, enrollment/progress/quiz/assignment/publication mutations. Login создаёт только тестовые sessions в QA SQLite. Для loading/error добавлен **QA-only** middleware с GET delay/503 только `/api/courses/`; после прогона control сброшен. Application backend/frontend исходники и API не менялись.

## 3. Что сохранять

| Поверхность | Реализация и полезное существующее решение |
|---|---|
| Общая система | `styles/v2-tokens.css`, `glass-materials.css`, `liquid-surfaces.css`: семантические Obsidian/Frost/Aqua tokens; A/B/C/D материалы; плотный reader/form layer; opaque/Firefox fallback |
| Landing | `HomeHero`, `AsciiLearning`, `LearningWorkflow`: самостоятельная типографическая композиция, original ASCII, один ограниченный parallax; реальные course discovery/CTA |
| Каталог | `CourseCatalog`, `CatalogFilters`, `CourseCard`: горизонтальные читабельные карточки, фильтрация реальных данных, labelled controls, отдельные loading/empty/error/retry |
| Course detail | `CourseDetail`: открытый hero, отдельная панель доступа, читаемая программа/состояние enrollment без изменения visibility |
| Lesson | `LessonView`, `LessonCourseSidebar`, `LearningContent`: compact1024, текущий урок/aria-current, независимые outline/progress состояния, плотная читательская поверхность, native media/captions |
| AI Guide | Один toggle/panel рядом с началом урока; Escape/focus restoration, доступный log/status, cancellation/session isolation; не плавающий overlay |
| Quiz/assignment | Native radio/checkbox, review-before-submit, независимое завершение урока; guarded pending submission, история, feedback, fixed rubric и реальные статусы |
| Profile | Независимые account/enrollments состояния и retry; Continue learning, реальные проценты, history/certificates, keyboard calendar |
| Studio | Операционная иерархия queues→summary→courses, единая sidebar/disclosure, контекст курса, guarded drafts, section/media references и семь publication gates |
| Auth | Общая frost-композиция Login/Register, label/password visibility/native validation и абстрактная optical sculpture |
| Theme/motion | Постоянный ThemeProvider, runtime View Transition/fallback, существующее сохранение состояния; `MotionConfig reducedMotion=user`, явная остановка Canvas/ASCII hidden/reduced |

Полный redesign этих экранов не обоснован. Глобальный backdrop и активная скульптура уже формируют характер; learning/studio должны оставаться спокойными.

## 4. Browser evidence и метод

Свежие измерения: [layout-results.json](screenshots/d80/layout-results.json), screenshots в [d80](screenshots/d80/). **364 готовых состояния =14 поверхностей×26 выбранных комбинаций**. Это выборочная матрица, **не** все6×3×2×2 для каждого экрана.

Поверхности: home, catalog-anchor (тот же mounted route `/`), public course detail, login, register; student Profile, lesson, раскрытый AI Guide; author Dashboard, metadata, curriculum с раскрытым уроком, assessment, review, publication. Проверялись saved synthetic headings, длинные RU/KK course title и feedback fixtures. В конце каждого route ожидался действительный компонент, не только shell/loading.

Комбинации:18 обычных (6ширин1440/1024/900/768/390/320×3языка, light/dark чередуются),6 root200 (каждая ширина с чередуемыми языком/темой),плюс390/RU/root200 обе темы. Имена/точные параметры каждой строки записаны. Темы задавались действующими tokens; это проверка layout/theme styles, не новая приёмка D4 reveal-animation.

**Результат:**0 отсутствующих ready components;0 сырых ключей из проверенного набора namespaces;0 form controls без label/aria-label/aria-labelledby в DOM-scanner. Это не полный accessibility audit: descriptions, семантика ошибок, aria-controls/focus order и composited contrast требуют отдельных проверок.

В обычном тексте page overflow0/252 состояний. В root200 зафиксировано20 whole-page overflow:8 записей landing/catalog (это4 уникальные комбинации одного route),12 записей шести author Studio поверхностей. Профильный calendar дал22 дополнительных raw bounds-срабатывания, но находится в предусмотренном `overflow-x:auto` scroller и не расширил документ. Их нельзя считать22 дефектами страницы. Fresh recheck при390px: document378px, calendar client312/scroll1538px, rectRight345px — внутренняя прокрутка подтверждена.

Keyboard: в Login последовательность username→password→password-toggle→submit→register→brand, у всех6 sampled targets solid outline. AI Guide Escape действительно закрыл панель и вернул focus. Mobile Studio Enter/Escape и Dialog containment имеют D7.5/предыдущие regressions; не выдаются за новый полный keyboard-only e2e D8.0.

Actual reduced-motion query=true, Liquid mode static, счётчик draws не менялся за2s. Локализованное empty state получено реальным search без совпадений; course404 — настоящим API404; skeleton/error503/retry — настоящим API через QA-only middleware. [states.json](screenshots/d80/states.json) подтверждает loading=true и восстановление карточек после retry. Внешний AI provider не вызывался: fresh AI loading/provider-error сценарий не повторён; его D6 evidence отдельно помечен историческим.

Native zoom:6 Ctrl+ попыток в Firefox BiDi **не изменили** width390/DPR1/root16px. **200% browser zoom NOT VERIFIED**; root font-size200% не равен browser zoom (px-controls вообще могут не масштабироваться). Не утверждается WCAG compliance или реальная touch-device проверка: это desktop headless emulated viewports.

Основной audit script сохранил364 результата и финальную summary, но exec session завершилась143 после evidence; это не выдаётся за exit0 тестовую suite. В дополнительных helpers были исправлены собственные неверные селекторы/раннее BiDi соединение; это не приложение. Сохранённые фактические DOM/layout измерения и browser observations отделены от automated-test PASS.

## 5. Приоритетные находки

| ID / приоритет | Статус | Место и воспроизведение | Воздействие / минимальное направление следующего этапа |
|---|---|---|---|
| A1 / P2, до визуальной приёмки | **CONFIRMED** overflow; CSS cause source-inferred | `/`,390RU/root200:document459px; hero right458.97px, h1 font80px, wrapper min-width:auto. `HomeHero.css:3,33`; `graphite-landing.css:3,9,30`. Также390KK401px,320EN379px | Заголовки/слова уходят вправо, workflow/closing наследуют min-content. Проверить minmax/min-width/перенос и доступный text scale, сохранить editorial композицию. Не скрывать overflow и не лечить уменьшением текста без bounds review |
| A2 / P2, до визуальной приёмки | **CONFIRMED** | Author390RU/root200:document404px, `.studio-footer-about`/nav right403.85px. `Footer.jsx:33–46`, `liquid-surfaces.css:42,50–51` | Две колонки остаются360–767px; длинная Studio ссылка и grid min-content расширяют shell. Локальный reflow/word wrapping, не переделка footer destinations |
| A3 / P2 | **CONFIRMED D7.5**, fresh effect limited | Shared sticky Header + программный scrollIntoView к heading в editor при320/root200. `Header.jsx`, `liquid-surfaces.css:39`, контентные scroll targets | Часть верха заголовка может быть под header. Проверить scroll-margin/focus visibility; текущий DOM доступен дальнейшим scroll. Не превращать в доказанный keyboard trap без воспроизведения |
| A4 / P3 semantic | **CONFIRMED source gap**, AT impact NOT VERIFIED | `AssignmentSubmission.jsx:148–149,159`: label есть, но file rules/error не связаны с input через aria-describedby/aria-invalid | Повторно сфокусированное поле не имеет программной связи с правилами/ошибкой. Добавить точные descriptions только для реального состояния; preserve role-alert, pending lock и draft |
| A5 / P3 maintenance | **CONFIRMED** |4 lint warnings в `tests/browser/studio-dashboard-runtime.mjs:12,15,27` | unused helper/expression/2 escapes; это QA source hygiene, не подтверждённый пользовательский дефект. Отдельная минимальная правка с прогоном самого runtime helper |
| A6 / P2 profiling | **CONFIRMED build warning**, user impact POTENTIAL | main JS501.04kB, shared Motion hook chunk122.61kB; eager CourseCatalog в `App.jsx:7`, global imports | Измерить production load/CPU перед split; warning не является доказательством плохого LCP/INP. Не повышать warning threshold вместо исследования |
| A7 / P2 profiling | **CONFIRMED bounded slow draws**, cause POTENTIAL | `App.jsx:58–60`, `LiquidEnvironment.jsx:31–59`, `glass-materials.css:38–49` | Ambient canvas и backdrop на reading/media/Studio. Headless draw counters ниже24/s; не доказана цена каждого слоя. Отдельно измерить GPU/CPU/frames на аппаратном Firefox, затем минимальная оптимизация при необходимости |
| A8 / P2 диагностика | **CONFIRMED единичное сообщение**, постоянный отказ NOT VERIFIED | baseline runtime log: dynamic import `/src/pages/Login.jsx` failure; форма позже присутствовала во всех26 login samples | Не установлены причина/точный navigation race. Не объявлять stale Vite или P0 regression без доказательства. Повторные3 открытия и200 JS module прошли без ошибок (`runtime-recheck.json`); исходная причина не установлена, production проверка остаётся отдельной |

Непереведённые `studioDashboard.*` в этом новом интегрированном runtime не воспроизведены. Это **не** доказательство причины старого owner screenshot. Missing namespace/stale bundle гипотезы без свидетельств не подтверждаются.

## 6. Motion и дизайн-архитектура

React19.2.8, Motion14.0.0, Router7.18.2, i18next; установленный Vite8.2.2 при manifest `^8.2.0`, без upgrade. Локальные Noto Sans/IBM Plex Mono и provenance/OFL сохраняются. Theme singleton (`theme/ThemeProvider.jsx`, `themeTransition.js`, `theme-transition.css`) не должен remount route tree. `main.jsx:24` задаёт reduced policy; `index.css:53` полностью отключает CSS animation/transition в reduced, но статические текстовые статусы остаются. Правила0.01ms не обнаружены; отсутствие движения не равно отсутствию полезной обратной связи.

Existing motion: Reveal/AnimatePresence/layout-position, idle ASCII Canvas, procedural liquid, auth optical sculpture, progress pulse/ring, D4 reveal/fallback и bounded parallax. CSS cascade имеет исторические amethyst/playground слои до актуальных liquid/glass overrides — это maintenance risk, не подтверждённая purple regression.

Impeccable context успешно прочитан, design world не менялся. Static detector `detect --json frontend/src`:12 findings (10 primary,2 advisory), не12 подтверждённых UX дефектов.7 side-tab и3 rounded-border accent findings относятся к callout/reading/optical/certificate CSS; необходимо учитывать семантику и утверждённый дизайн.2 grid advisories относятся к KnowledgeJourney/cinematic legacy; прямых JSX-потребителей извне компонента/активного cinematic-css import в поиске не найдено. Не основание менять текущий hero. Полный raw detector остаётся в QA-dir. Независимый нативный frontend_reviewer провёл source-only read-only review, подтвердил footer cascade и semantic file-input gap; не запускал собственный браузер/тесты.

## 7. Performance baseline

Django system check на изолированных settings:0 issues. `git diff --check` PASS; новых application tests не добавляли и full frontend/Django suites в D8.0 не повторяли, поскольку application code не менялся.

Свежие `npm run lint` и `npm run build -- --outDir ../.local-d80-qa-20261204/build` завершились0. Билд4.62s. Основной chunk501.04kB/gzip149.47kB по Vite; другие крупные JS: useMotionPreferences122.61/39.98, api107.04/38.81, LessonView68.29/19.05kB. [build-chunks.json](screenshots/d80/build-chunks.json) содержит точные bytes и отдельный Python gzip (другой compression level, не идентичен reporter gzip). Route lazy loading для Detail/Lesson/Profile/Studio/auth уже есть; его сохранить. Нет основания добавлять библиотеку для снижения warning.

[Canvas measurements](screenshots/d80/performance.json): home59draws/5.011s≈11.77/s; lesson44/5.032s≈8.74/s; Dashboard31/5.046s≈6.14/s. Это число обновлений Canvas, не rendered FPS. Headless Firefox SWGL сообщал framebuffer mapping limitation, прогоны также выполняли вторую browser сессию. Не локализована стоимость Canvas против blur/layout/других нагрузок. Sustained24FPS **не установлено**. Lighthouse/CWV/INP/LCP/CLS/сеть мобильного устройства не измерялись; production preview timing не получен. Не переносить dev timing на production.

Локальная static typography loading:4 Noto subsets +IBM TTF; фактические размеры доступны в `public/fonts`. Token-only contrast:dark text17.05, dark muted9.24,light text14.17,light muted6.91,light action6.21,dark action11.81. Это [расчёт solid pairs](screenshots/d80/token-contrast.json), **не** pixel/composited contrast стекла над движущимся фоном. Такой pixel review остаётся отдельной задачей.

## 8. Motion references и ранжирование

Проверены [MOTION_REFERENCES.md](MOTION_REFERENCES.md): React Bits Micro — source examples/registry и отдельный Pro; основной repo сейчас MIT+Commons Clause. DesignBookmark — собственные и внешние Motion demos, PRO, отдельная skills directory; универсальная code-license не подтверждена. Ничего не устанавливалось, не покупалось и не копировалось.

Предлагаются только4 enhancement: (1)общий saving/saved/failed indicator; (2)короткий accessible expand/collapse AI Guide/navigation; (3)анимация **подтверждённого** progress update; (4)сдержанное появление Studio notice. Ранжирование benefit/a11y/cost/complexity/design/license — в reference doc. Все можно реализовать своим CSS/SVG на существующем MIT Motion. Сначала исправить reflow/accessibility, затем motion. Не вводить drag/hold для обязательного submit/publication. RAG retrieval/source UX отложен до отдельного реального F-контракта, не симулировать reasoning/источники.

## 9. Предлагаемый план D8.1–D8.5

| Этап | Точный scope | Gate / тесты |
|---|---|---|
| **D8.1 рекомендован первым** | Локальные reflow главной и footer; safe scroll-target visibility; связь file rules/error с input. Без смены палитры/композиции/API | Реальный Firefox364 baseline cases + целевые390RU/KK,320EN/root200, header focus; regression на widths/перенос/describedby; полный frontend/lint/build |
| D8.2 | Keyboard/focus и AT/manual a11y; настоящий200% zoom; Chromium если доступен без установки или отдельно одобрен | Orca с действительным display на isolated app, keyboard-only lesson/Studio, native zoom screenshots; не объявлять полный WCAG по scanner |
| D8.3 | Не более4 motion candidates по отдельному одобрению; сначала statuses и expandable panel | Real save success/failure/newer-input, pending duplicates, reduced, Escape/focus, session switch, no-remount media/draft; без новых deps |
| D8.4 | Production performance profile; оценка global ambient budget и chunk attribution; только измеренные оптимизации | Before/after trace на аппаратном Firefox, field-like slowCPU/network, draw/pause/hidden; preserve glass fallback/theme and media seeking; не отключать StrictMode |
| D8.5 | Интегрированный regression/визуальная приёмка после scoped fixes | Full frontend+isolated backend relevant suites, Firefox/доступныйChromium, owner D5/D6/D7/D8 screenshots; security/access/progress/certificates/media intact |

Это последовательный план; D8.1 здесь не начат. Не переоткрывать assessment/certificate/publication policy и не начинать F автоматически.

## 10. Предварительная Impeccable technical assessment

Экспертная шкала0–4 по загруженному audit rubric, **не измеренный WCAG/Lighthouse score**:

| Измерение | Оценка | Обоснование / предел |
|---|---|---|
| Accessibility |2 | Семантические controls/status уже есть; reflow/description gap и AT/native zoom не закрыты |
| Performance |2 | Lazy routes/quality/pause имеются; main warning и bounded draw measurements требуют профиль |
| Themes |3 | Семантические обе темы и fallbacks; composited contrast не доказан полностью |
| Responsive |2 | Обычные sampled размеры без document overflow; root200 ломает landing/footer |
| Integrity |3 | Специфичная продукту система, guards/правдивые состояния; исторические CSS слои и pending owner acceptance |
| Итого |12/20 | Ограниченный baseline, не рекомендация полной переделки |

Новых подтверждённых P0/P1 функциональных blockers этот аудит не установил. A1/A2 — конкретная reflow работа до визуальной приёмки; остальные пункты требуют отдельного ограниченного исправления/проверки, не скрытого расширения scope.

## 11. Что должен решить владелец

1. Одобрить D8.1 с перечисленными reflow/semantic исправлениями, сохраняя нынешнюю композицию.
2. Для D8.2 выделить аппаратный Firefox+Orca/native zoom и решить, нужна ли отдельная установка Chromium; этот аудит её не разрешает.
3. Выбрать максимум предложенных4 motion улучшений после accessibility; новые assets/packages не нужны.
4. Подтвердить визуально D5/D6/D7/D8, отдельно от автоматической технической приёмки. Не считать этот отчёт разрешением публиковать Course10 или включать сертификаты.

Рекомендуемые Impeccable действия для будущих разрешённых этапов: `adapt` (reflow), `harden` (descriptions/errors), `animate` (выбранный feedback), `optimize` (после профиля), затем `polish` и повторный `audit`. Эти команды в D8.0 не применялись к исходникам.

## 12. Evidence и финальная сохранность

Репрезентативные фактические скриншоты:

- [Главная desktop dark](screenshots/d80/home-1440-ru-dark-normal.png).
- [Главная390RU/root200 — воспроизводимый defect](screenshots/d80/home-reduced-390-ru-text200.png).
- [Каталог390RU](screenshots/d80/catalog-390-ru-dark-normal.png).
- [Course detail1440dark](screenshots/d80/course-1440-ru-dark-normal.png).
- [Login390](screenshots/d80/login-390-ru-dark-normal.png), [Register390](screenshots/d80/register-390-ru-dark-normal.png).
- [Profile390](screenshots/d80/profile-390-ru-dark-normal.png), [Lesson390](screenshots/d80/lesson-390-ru-dark-normal.png).
- [AI Guide390](screenshots/d80/guide-390-ru-dark-normal.png).
- [Dashboard1440](screenshots/d80/dashboard-1440-ru-dark-normal.png), [Assessment390/root200](screenshots/d80/assessment-390-ru-dark-text200.png).
- [Footer390RU/root200](screenshots/d80/footer-390-ru-text200.png).
- [Loading](screenshots/d80/catalog-loading-1440.png), [Error](screenshots/d80/catalog-server-error-1440.png), [Empty](screenshots/d80/catalog-empty-390.png).

Просмотренные images подтверждают clipped hero и общую читаемую структуру; автоматические bounds не заменяли визуальный просмотр. Полный перечень paths/размеров/SHA — `screenshots/d80/evidence-inventory.json`. Доказательства относятся к состоянию uncommitted source на момент аудита, не к одному HEAD без WIP. Ни один screenshot не является owner approval.

Финальная сверка4771 существовавшего файла: **изменённых0, отсутствующих0**. SQLite/settings SHA256 совпадают со стартом. Это включает ранее инвентаризированные source/production/QA files, но не является новым полным архивом ignored media/node_modules. Реальные media не открывались на запись. Read-only course flags:Course8 published=true,Course10=false. Branch/HEAD прежние, index пуст; staging/commit/push/branch operations не выполнялись.

Git после аудита:40 прежних tracked modifications,102 untracked status entries. Новые категории:два запрошенных документа, `docs/design/screenshots/d80/` (48PNG и JSON evidence, полный inventory), `.local-d80-qa-20261204/` (только локальная QA, не candidate для Git). Никакие существующие project-memory/source/config/content файлы не правились; для read-only аудита новые факты записаны в этот отчёт, не переписывая прежние snapshots.

Django/Vite/оба Firefox остановлены; TCP8280/5280/9380/9381 закрыты. Тестовые артефакты и синтетическая SQLite сохранены, удаления нет. `git diff --check` PASS; Markdown local links проверены, missing0. Targeted scan новых public JSON не нашёл JWT-подобных значений или тестового password. Это ограниченная проверка evidence, не утверждение о полном secret-аудите репозитория.

**Итог D8.0:**baseline и план подготовлены. Рекомендуется отдельное одобрение D8.1, затем измеренная последовательность выше; визуальная приёмка владельцем и F/publication не подменяются результатом аудита.
