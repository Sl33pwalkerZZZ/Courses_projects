# D8.4 — измерение frontend performance и точечная оптимизация

Дата:2026-12-08. `design/d6-learning-profile`, HEAD `ab28f5f`. D8.5 и F-этапы не начаты. Это performance работа над существующим Obsidian/Frost/Aqua, без редизайна или изменения бизнес-правил.

## 1. Сохранность и окружение

До работы:47 modified tracked/119 untracked status entries, index пуст. Сохранённый status-before включает уже созданный новый QA directory; исходные числа выше приведены без него. Сохранены status/diff и SHA-256 inventory существующих Git tracked/untracked файлов в новой `.local-d84-qa-20261208/`; рабочая SQLite и локальные settings включены явно и совпали также с D8.3. Перед редактированием сохранены исходные bytes в `source-before/`. Никаких reset/restore/clean/stash, branch operations, staging/commit/push; прежние D6–D8 изменения сохраняются.

Прочитаны AGENTS/PRODUCT/DESIGN, memory/decisions/roadmap, D8.0–D8.3 и релевантные D6/D7 QA. Использован Impeccable context/optimize/craft-floor, без установки tooling и новых зависимостей.

- Linux6.12.48, KVM, доступный Intel i5-12450H/8 logical CPUs, около7.8GiB RAM, swap используется. Это виртуализированное окружение, не физический low-end mobile.
- Существующий Node24.21.0, Vite8.2.2, React19, Firefox143 headless с отдельными профилями, software-rendering diagnostics SWGL.
- Реальный production build, а не dev HMR: baseline5384, final5385, отдельный verification-preview5386; все `/api` proxies только на Django8284.
- Независимо проверены DATABASES/MEDIA_ROOT/PUBLIC_MEDIA_ROOT под `.local-d84-qa-20261208/`. SQLite backup API копировала **синтетическую D8.3 QA-базу**, не рабочую; только synthetic courses1–3, synthetic accounts/media. Никаких реальных account/progress/media writes.
- Локальная сеть без искусственного ограничения bandwidth/CPU, gzip preview по фактическому ResourceTiming. Width390/320 — desktop responsive viewport, не тест производительности телефона.
- Отдельный reduced-motion профиль. Chromium и AT не устанавливались; ограничения D8.3 остаются.

## 2. Методика baseline

До UI изменений сохранены production artifacts, Vite manifest, module map (через QA-only generateBundle),60 load samples:10 routes ×3 repetitions ×2 cache modes. Cold — `network.setCacheBehavior:bypass`; warm — cache-enabled prime и повторная navigation. В этом preview warm ResourceTiming не показал устранения reported JS transfer: нельзя выдавать его за доказанный cache-hit выигрыш.

`readyMs` — внешнее wall-clock время navigation + появления конкретного DOM selector. Это не TTI и не Core Web Vital. Снимок ресурсов/наблюдений через400ms после ready. Доступны paint и largest-contentful-paint; записаны buffered **LCP observations в этом окне**, не field p75 и не финальный LCP полного документа. Firefox не поддержал layout-shift/longtask; CLS/TBT/long-task score не вычислялись. Event entries без репрезентативного interaction workload не дают INP: INP не заявляется.

Production DevTools hook использован только для счётчика commits, не actualDuration/React Profiler cost. Нельзя выводить стоимость каждого React render из количества commits.

Baseline cold/warm ready median(ms), JS transfer/decoded bytes и JS/resource counts по первому cold sample:

|Route|Ready cold/warm ms|Reported JS transfer B|Decoded JS B|JS/all resources|
|---|---:|---:|---:|---:|
|home|474/392|231522|736871|6/12|
|login|671/637|235606|743818|9/14|
|register|656/636|235697|744116|9/14|
|course|749/679|252992|796351|12/21|
|profile|788/726|242419|769747|10/23|
|lesson|1084/963|265092|829000|17/33|
|dashboard|1005/845|247287|769445|17/28|
|editor|1575/1055|247287|769445|17/27|
|curriculum|1112/1176|261211|808246|20/30|
|assessment|1313/1240|267748|823482|23/38|
Публичные первые четыре маршрута baseline были anonymous; profile/lesson — student, Studio — author. API и fixture-нагрузка реальные, внешний AI provider не вызывался.

## 3. Состав bundle

Нормальный итоговый `npm run build`: main `index-BhbYMi79.js` **503.64kB /150.40kB gzip** по Vite. Warning >500kB **сохранён**; chunkSizeWarningLimit не менялся.

В сопоставимом QA production build:

|Artifact|Baseline decoded bytes|Final decoded bytes|
|---|---:|---:|
|main entry|503099|503643|
|Motion shared (`useMotionPreferences-*`)|122619|122619|
|shared router/React/API (`api-*`)|107022|107022|

Полные точные filenames/sizes актуальных JS chunks: `docs/design/screenshots/d84/bundle-sizes.json` (по final Vite manifest; gzip9 estimate отдельно от Vite gzip). QA outDir сохраняет также старые experimental files: в inventory они не включены. Module-analysis hook видит source membership до финальных Vite hash/preload transformations, поэтому окончательные filenames берутся из manifest. Обычный final build создан в свежем `standard-build/`.

Main вырос лишь на544 bytes из-за checked renderer/fallback. Это сознательный небольшой code-size trade-off за меньшую canvas-работу, **не bundle-size победа**. Имя shared chunk не означает его единственное содержимое.

Module map показывает основные contributors (renderedLength **до финальной минификации**, нельзя складывать как gzip budget):

- `react-dom/cjs/react-dom-client.production.js`:453162;
- `i18next/dist/esm/i18next.js`:75073;
- RU/KK/EN JSON:61264/59654/58637. Исходные UTF-8 файлы вместе249738bytes; все три словаря доступны синхронно с запуска;
- Motion shared содержит projection node39193, drag controls13425, VisualElement10321 и animation machinery. Каталог действительно использует `layout="position"`; удалять projection/drag глобально без проверки feature set нельзя;
- router/React/Axios разделяют общий chunk; pathname `react-router/dist/development/...` сам по себе не доказывает dev build — измерен Vite production output;
- metadata всех emitted chunks:556 положительно rendered source modules,0 duplicate module IDs. Это не число загруженных browser resources: home запрашивает6 JS-файлов.

CourseDetail, LessonView, Profile, auth и Studio уже используют React.lazy; Studio CourseEditor/Publication named exports совместно используют существующие chunks. Studio и LessonView/Profile route modules **не присутствуют в eager entry graph анонимного home**. Их код остаётся lazy, серверные данные не embedded в static build.

### Отклонённый эксперимент: lazy всего CourseCatalog

Он уменьшил entry503099→485828bytes и direct Login transfer примерно на4.3kB. Но homepage требовал дополнительную загрузочную ступень; первый сравнительный прогон ready median474→749ms. Три повтора/разный порядок не доказывают точную причинную задержку, но **пользы для критического hero не доказано**, экономия direct routes невелика.

Эксперимент отклонён. Перед восстановлением App проверено, что его bytes равны ровно нашему ожидаемому diff; затем записаны saved pre-D8.4 bytes. `App.jsx` **итогово не изменён**, existing Suspense/ErrorBoundary/session keys не переписывались. Не использовался git restore/reset. Измерения эксперимента сохранены, он не выдаётся за выполненную оптимизацию.

Асинхронные словари и широкая замена Motion оставлены отдельно: это требует явного startup/language/failure UX, layout-animation проверки, больше кода и regression риска. Не добавлялись manualChunks, service worker, публичный cache или dependency upgrades.

## 4. React и network наблюдения

- Baseline home2 commits до settled sample; Profile8–10, Studio примерно6–9, lesson7–12 при независимых API/media updates. Это не подтверждение лишнего рендера: компоненты намеренно показывают частично доступные данные.
- В отдельном idle animation sample home — **0 React commits** при продолжающемся Canvas. Переносить эту анимацию в React state либо массово добавлять memo/useMemo/useCallback нет основания.
- В sampled production load windows не обнаружены повторные GET к одному API path. Dev StrictMode duplicate requests не смешиваются с production данными.
- Способность backend/course/session response caching не менялась. Private/no-store, playback grants, ownership/enrollment и API schemas сохранены. Никакого prefetch защищённых уроков для anonymous/catalog.
- Eager fonts — существующие self-hosted OFL assets; среди потенциально тяжёлых файлов IBM Plex TTF≈136KiB и Noto LatinExt≈168KiB. Это размеры файлов, а не утверждение, что каждый язык скачивает каждый subset. Бинарные шрифты/медиа не изменялись.
- Synthetic lesson media около2секунд: эти network результаты не экстраполируются на production MP4/CDN и реальные большие проекты.

## 5. Принятая оптимизация: ASCII canvas batching

Подтверждённый hotspot: `AsciiLearning` делал отдельный `fillText` для каждого non-space glyph grid88×48 — сотни/тысячи вызовов. Новый `createAsciiRenderer` рисует строку одним вызовом **только** когда:

1. Canvas поддерживает letterSpacing;
2. реальные metrics всех authored glyphs/space одинаковы;
3. advance конечен и положителен.

Tracking компенсирует `cell - measuredAdvance`, сохраняя authored grid. Контекст принадлежит AsciiLearning с исходным tracking0px. Metrics кэшируются по font/cell и инвалидируются после `document.fonts.ready`; state возвращается в finally. Без нужных возможностей или при proportional fallback выполняется **прежний per-character алгоритм**. Нет maxWidth distortion, изменения геометрии/скорости/генератора/цветов или ассетов.

CPU microbenchmark в настоящем Firefox:20 draws на trial,8 counterbalanced trials, одинаковые frames0/3/9, loaded IBM Plex, readback включён одинаково в оба пути. Это время Canvas submit+amortized readback в microbenchmark, не полное GPU-frame time/whole-page CPU.

|Canvas fixture|Старый median ms/frame|Итоговый helper median|Уменьшение|
|---|---:|---:|---:|
|600×600, DPR1.5|3.225|1.250|61.2%|
|290×370, DPR1|2.375|0.700|70.5%|

**Шесть frozen-frame полных RGBA сравнений дали0 изменённых pixels**, не только сходную bounding box. Источник `ascii-final.mjs` использовал фактический итоговый helper. Предварительный prototype также дал0 alpha differences, но итоговые показатели выше относятся уже к реальной реализации. Это не доказательство каждого viewport/другого браузера; fallback и resize/font tests закрывают соответствующие статические ветви.

Offscreen/hidden cleanup, elapsed clock, DPR, mobile quality, theme mutation, static reduced fallback остались прежними. Liquid Glass/filter CSS, D4 и D8.2 effects не удалялись.

## 6. Корректность повторного сравнения и frame pacing

После первого final run обнаружено: reused preview-origin восстановил author session перед публичными маршрутами. **Эти первые public final samples не считаются сопоставимыми с anonymous baseline**, сохранены как raw diagnostics; не использованы для обещания ускорения. Защищённые маршруты явно перелогинивались в заданные роли, но последовательные прогоны всё равно подвержены дрейфу окружения.

Выполнен отдельный balanced interleaved A/B:30 navigations,5 repeats для home/login/editor на каждой из frozen baseline/final сборок, одинаковые явно проверенные auth/theme/locale, cache bypass. Для public endpoints удалены только synthetic browser session keys обоих isolated origins; editor — author в обоих.

|Route / состояние|Baseline ready median|Final ready median|
|---|---:|---:|
|Home / anonymous|799ms|606ms|
|Login / anonymous|769ms|801ms|
|Editor / author|1302ms|1405ms|

Есть заметный warm-up/дисперсия даже внутри5samples. Нельзя приписать эти point estimates общему ускорению/регрессии приложения от544bytes helper или обещать LCP improvement. **Доказанный выигрыш — только узкая canvas-работа**, не универсально более быстрая навигация.

Bounded RAF observations: baseline3сек p95≈34.06ms, отдельный ранний эксперимент≈17.32ms, final sequence≈45ms. В трёх counterbalanced2сек samples p95 baseline[33.34,33.32,17.04], final[17.42,17.28,33.32]ms. Это variable frame intervals, не Long Task attribution. Liquid/ASCII authored draw caps сохраняются; **sustained60/24FPS не установлены**, D3.2 performance вопрос не объявляется закрытым. Heavy backdrop paint/GPU cost не профилировался DevTools trace; не применялось слепое снижение blur.

## 7. Regression и настоящий production browser

Изменённые файлы:

1. `frontend/src/components/landing/AsciiLearning.jsx` — вызов checked renderer и font-ready invalidation;
2. `frontend/src/utils/asciiCanvas.js` — новый renderer;
3. `frontend/tests/ascii-canvas.test.mjs` —6 новых meaningful tests: batching/advance, unsupported/proportional fallbacks и coordinates, cache/font/size invalidation, real frame draw count, finally restoration;
4. `frontend/tests/browser/studio-dashboard-runtime.mjs` —4 warnings cleanup;
5. `docs/design/D8_4_PERFORMANCE.md`;
6. `docs/project-memory/CURRENT_STATE.md`;
7. `docs/project-memory/DECISIONS.md`.

App, Vite production config, package/lock, backend и API не менялись. QA configs живут только в новой local directory, analyzer не включён в production config.

Warnings cleanup: удалён unused `go`; Promise resolve/reject ternary заменён эквивалентным if/else; template regex переведён в `[.]`/`[a-zA-Z0-9_]` с той же ASCII `\w` семантикой. Assertions не ослаблены, eslint-disable отсутствует. Финальный **lint0errors/0warnings**.

Production browser QA с реальным Django:

- **80/80 layout states** на10 representative routes, widths1440/768/390/320, обе темы; RU1440/320, EN768, KK390 — это не полный Cartesian product всех языков/размеров. Управление theme/locale использует настоящие mounted controls, часть actions программная, не manual-only.
- **11/11 interaction assertions**: accessible existing lazy-loading status; настоящий Login JS503 → existing PageErrorBoundary → Retry reload recovery; AI Escape/focus и retention текста; тот же играющий video node/captions после смены темы; pause/src cleanup при уходе; theme/draft/focus preservation; Stay/Discard; после входа student недоступен instructor workspace.
- Для failure/delay отдельный QA preview менял **только статическую выдачу Login chunk**. API настоящий, не mock. Два console errors относятся к намеренно сломанному module/MIME и import rejection. В baseline load run console0; безошибочность всех окружений/шрифтов не обещается.
- Native confirm responses через WebDriver handleUserPrompt, не ручное управление системным диалогом. В журнале также обработан synthetic beforeunload; никаких реальных saves/publication/assessment submissions.
- Reduced-motion профиль: static ASCII без canvas, static liquid draw counter не меняется за700ms,320px scroll/client308/308. Настоящая скрытая вкладка подтвердила остановку liquid counter и возобновление после activate; offscreen ASCII остановлен в обоих production прогонах. Visibility results сохранены; источник cleanup не менялся.
- Protected video/native audio/captions используют прежний API, cookies/grants/Range. Отдельный завершающий production Firefox check защитного blob audio подтвердил controls,readyState4,duration2sec,time>0,error=null; play запускался browser media API с muted, человеческое прослушивание не заявляется. В D8.4 проверялись lifecycle/theme/captions; полный Range/security контракт дополнительно прошёл existing frontend regressions, новый backend E2E не заявляется.

Отдельные native readonly `frontend_reviewer` и `security_reviewer` выполнили source review; supported blockers не нашли. Они не запускали тесты/браузер/DB. Неблокирующая оговорка renderer: он не рассчитан на чужой context с заранее изменённым tracking; ownership/default0px документированы.

## 8. Реально выполненные команды

Из frontend, existing NVM PATH:

```sh
node --test tests/ascii-canvas.test.mjs tests/ascii-learning.test.mjs tests/session-isolation.test.mjs tests/motion-feedback.test.mjs tests/design-foundations.test.mjs tests/playground.test.mjs tests/lesson-video.test.mjs tests/ai-guide.test.mjs tests/studio-course-draft.test.mjs tests/studio-assessment-draft.test.mjs
node --test tests/*.test.mjs
npm run lint
npm run build -- --outDir ../.local-d84-qa-20261208/standard-build
```

- Focused **138PASS/0FAIL**.
- Full **614PASS/0FAIL/0SKIP** (608 baseline+6 новых).
- Lint **0errors/0warnings**.
- Build PASS, main503.64kB warning остаётся.
- `PYTHONPATH="$PWD/.local-d84-qa-20261208:$PWD" DJANGO_SETTINGS_MODULE=qa_settings .venv/bin/python manage.py check`:0issues.
- `git diff --check`:PASS; index пуст.
- Backend models/views/caching не менялись; backend test suite и миграции не запускались, их прежние результаты не выдаются за новый прогон.

Первый focused запуск нашёл ошибку в **новом тесте**: undefined supported option ошибочно считалась false. Исправлено на explicit `===false`, итоговые реальные ветви PASS; assertions не удалены. Финальная полная suite запущена после отклонения lazy experiment. QA CLI config bundling печатает warnings об optional `esbuild` import внутри Vite; новых packages не устанавливалось, нормальный production build не содержит этих QA-config warnings.

## 9. Доказательства, ограничения и следующий этап

`docs/design/screenshots/d84/`: baseline/final home captures, loading/error, representative final pages, baseline module/load data, paired loads/frames, actual renderer pixel/CPU measurements,80-case geometry и11-case verification JSON. `.local-d84-qa-20261208/` хранит команды/configs, isolated fixture, raw logs/builds и backup bytes; это local-only, не план staging. Пароли/JWT/private records не включаются в отчёт.

Не измерены: field Web Vitals/p75, INP, CLS, Long Tasks, sustained FPS, реальные mobile/network ограничения, Chromium/GPU trace, стоимость больших реальных videos/курсов, полный React actualDuration profiler. Root font/native zoom D8.3 не повторяются и не выдаются за новый D8.4 тест.

Рекомендации для review перед D8.5:

- принять или отклонить measured ASCII-only optimization и warnings cleanup;
- сохранить bundle warning как известный долг. Отдельно согласовать async locale startup/error UX или Motion feature split, а не превращать D8.5 автоматически в рефакторинг;
- выполнить integrated acceptance на доступных реальных устройствах/Firefox и согласованном Chromium/AT, с исходными session/draft/media сценариями;
- production-origin compression/cache/security/device measurements требуют соответствующего deployment окружения; backend cache в D8.4 не менять;
- не считать bounded RAF/pixel samples доказательством полной accessibility/performance сертификации.

D8.4 останавливается на owner review. D8.5/F stages не начаты; никакой публикации Course10 или включения сертификатов.


## 10. Заключительная сохранность

Итоговый SHA-256 audit: **8860 исходных файлов,0 missing**; changed только четыре явно разрешённых существующих файла: AsciiLearning.jsx, ранее untracked dashboard runtime test, CURRENT_STATE.md, DECISIONS.md. Новые renderer/test/report/evidence вынесены в список выше. App совпадает byte-for-byte с pre-D8.4. Рабочая SQLite и config/settings.py SHA-256 неизменны; Course8 published=true/Course10=false проверены readonly. Существующие media не изменялись; tests/storage были изолированы.

Финальный status: **48 modified tracked /124 untracked entries**, index пуст, branch/HEAD неизменны. Все созданные D8.4 порты8284/5384/5385/5386/9487/9488 закрыты; teardown подтверждён socket check. Полные локальные evidence — preservation.json/status-after.txt/stopped-ports.json; ни staging, ни commit, ни push не выполнялись.
