# D8.5 — финальная интеграционная проверка D-фазы

Дата: 2026-12-09. Ветка `design/d6-learning-profile`, HEAD `ab28f5f`.

## Вывод

**READY FOR OWNER REVIEW — техническая приёмка с оговорками.** Новых подтверждённых P0/P1 блокеров учебного, авторского или security workflow не найдено. Один подтверждённый P2 reflow-дефект исправлен и повторно проверен. Это не утверждение полного WCAG/cross-browser соответствия, не согласие владельца с визуальным дизайном и не разрешение на F1–F7, публикацию, сертификаты или Git checkpoint.

## Безопасность и изоляция

Индекс на старте пуст. Все D6–D8 WIP сохранены; релизная и master ветки не изменялись. Исходный snapshot содержит9971 hash records Git-visible tracked/untracked файлов плюс явно включённые рабочую SQLite/settings. Список/patch находятся только в локальном QA-каталоге; приватные настройки не включены в evidence.

До migrate/seed проверены resolved paths:

- settings `qa_settings`, каталог `.local-d85-qa-20261209/`;
- DATABASE `.local-d85-qa-20261209/isolated.sqlite3` — создана с нуля, рабочая БД не копировалась;
- MEDIA_ROOT `.local-d85-qa-20261209/private/`;
- PUBLIC_MEDIA_ROOT `.local-d85-qa-20261209/public/`;
- Django127.0.0.1:8285, Vite127.0.0.1:5285, отдельный production preview127.0.0.1:5385;
- `MAILERS.default.BACKEND=django.core.mail.backends.locmem.EmailBackend`, внешняя почта исключена;
- `GROQ_API_KEY` явно пустой в QA environment, fallback чтения реального ключа из.env исключён; подменена только `generate_answer`, настоящий Django/ORM/React остаются;
- `CERTIFICATES_ENABLED=False`, `CERTIFICATE_PUBLIC_ORIGIN=''` только в отдельных QA settings;
- тестовые роли student/author/admin/другой student/другой author/staff созданы синтетически. Пароли и JWT не публикуются.

Тестовые settings `test_settings` исключают browser-failure middleware и используют in-memory TEST SQLite; `file_test_settings` направляют TEST только в отдельный `stream-test.sqlite3`. Для production preview явно определён `/api` и proxy8285. Обычный build с возможным API fallback8000 **не использовался для мутационных browser проверок**.

Первый запуск QA settings остановился до migrate из-за конфликта старых EMAIL_* с Django MAILERS. Исправлен только новый локальный QA settings. Первый Django suite ошибочно включал browser-provider patch и получил3FAIL/1ERROR в AI tests. Повтор без этого middleware:365PASS/1SKIP. Ошибки настройки контура не представлены как ошибки приложения или успешный первый прогон.

## Реальный public/student workflow

Все нижеописанные UI действия выполнены Firefox против настоящего изолированного API. Ввод/клики/выбор файлов автоматизированы; это не ручная приёмка владельцем. API и ORM assertions отделены от UI.

| Область | Результат | Метод и доказательство |
|---|---|---|
| Каталог | PASS | API503→error→Retry/loading→данные; поиск без результатов, level filter/reset; реальные footer anchors. `public-results.json` |
| Регистрация/вход | PASS | Новый student создан через форму регистрации, затем повторно вошёл. Empty Profile корректен. Пароли не записаны в public evidence |
| Зачисление | PASS | Через UI подана заявка, администратор одобрил через UI; до этого lesson403, после доступ есть |
| Программа/навигация | PASS | Созданы2модуля/3урока; current lesson, compact navigation, previous/next; разрешённый curriculum без выдуманного progress |
| Медиа | PASS | Настоящее синтетическое MP4 декодировано(videoWidth320,time>0), audio time>0; seek1.25, captions mode showing/cue text, реальный Range206. Не повторный прогон всех реальных MP4 Course10 и не human listening approval |
| AI Guide | PASS | Real API+mock external provider: question/loading/reply, failure/retained question/retry, clear, Escape/focus, другой урок получает пустой draft/log; pending cancellation проверена отдельно. `learning-core-results.json` |
| Quiz | PASS | Через UI синтетические15вопросов:10/15=66.67%FAIL,11/15=73.33%PASS при70%; mobile map, confirmation, обе попытки сохранены. После quiz completion уроков оставался0. `final-synthetic-state.json` |
| Проект | PASS | Failed POST сохраняет текст+настоящий выбранный TXT; pending fieldset/aria-busy и duplicate protection; UI rejection v1→revision v2→UI approval92/100. Обе версии/feedback/четыре критерия видны, approved form locked |
| Прогресс/Profile | PASS | Только три явных completion действия дали100%; повторный вход сохранил результат. Refresh и initial partial failures account/enrollments не скрывают независимые данные; retry возвращает данные; другой student не видит чужие курсы |
| Сертификат | PASS, выдача отключена | В server fixture созданных certificates0; disabled issuance отказала author/student. Существующий приватный PDF контракт проверен Django tests; реальные записи не открывались/не менялись |

Review scores синтетической отклонённой версии тоже92: rejection является явным решением преподавателя, а не автоматическим следствием суммы. Принятой является только v2, linked через `previous_submission_id`.

До отправки student quiz API не содержит `is_correct`/explanation. После попытки собственный сохранённый feedback с ключами — действующий разрешённый контракт. Mock external AI ответ сам по себе не доказывает качество реального Groq: prompt/data allowlist и запрет assessment leakage дополнительно проверены source/security review и Django tests.

## Instructor Studio / admin

Курс1, модули, три урока и два раздела созданы **через UI**, не прямой подстановкой source_sections. Отдельно seeded synthetic CourseImport и неполный quiz для readiness blocker. Видео/VTT/audio загружены через UI; video+VTT атомарно перемещены к Practice; rename→Application сохранил оба anchor. Student увидел сохранённую инструкцию final_media_project.

Создание/повторное открытие quiz и assignment, failed/delayed saves, сохранность более нового ввода проверены. Отдельные synthetic visual/guard fixtures обеспечивают длинные названия и редактируемые формы без реальных submissions locks; их создание не объявляется UI authoring.

**Все пять guards:39 итоговых уникальных assertions PASS** (`guards-final-results.json`): metadata, lesson, quiz, assignment, newcourse. Back проверяется внутри SPA history; Stay удерживает draft, Discard ведёт на Dashboard и reopen возвращает сохранённый baseline. Failure сохраняет ввод; concurrent requestSubmit даёт один write. Четыре существующих редактора сохраняют более новый ввод после delayed response и затем корректно save/reload. Newcourse блокирует fieldset во время POST вместо разрешения позднего ввода, сохраняет draft при failure и нормально redirect после create. Во всех пяти смена аккаунта очищает старый draft; чужой автор не получает формы чужого курса. Native beforeunload/browser dialog buttons keyboard-only вручную не тестировались: prompt responses задавал WebDriver.

Publication14 assertions PASS: incomplete quiz ведёт к нужному assessment editor; два confirmations и реальные серверные gates; GET/POST failure/retry; duplicate submit blocked; принятая заявка остаётся pending при refresh failure. Изменение metadata создаёт stale fingerprint; author не может approve; другой author404. Admin approval stale request отклонён, затем admin rejection, новая author request и admin approval публикуют **только synthetic course1**. Действующие требования и роли не менялись.

## Найденная регрессия и минимальная правка

На320px/EN/light/root200 реальный document scrollWidth321 при client308. DOM и TextRange указали единственный offender: inline span `Question 1 of 1`, right320.833. Summary имеет208px, font28px, white-space normal. Между текстом summary и вложенным inline span нет whitespace boundary; 12px inline margin не создаёт точку переноса перед Question.

Изменён только `.quiz-question-map summary span` в `frontend/src/components/LessonQuiz.css`: `display:block`, margin-block-start4px, `overflow-wrap:anywhere`, прежний muted token сохранён. Позиция вопроса теперь вторична и находится на отдельной строке; above600 summary скрыт как раньше. Нет clipping, уменьшения шрифта, изменения текста/JS/API/scoring.

Regression в `frontend/tests/assessment-readability.test.mjs` закрепляет block/wrapping/no-clipping CSS и RU/KK/EN position/current markup. Это structural CSS/SSR test, не подмена браузерной проверки. После:308/308, offending elements/texts0. Итоговая матрица повторена полностью. До изменения bytes двух файлов сохранены сSHA в локальном `fix-before/`.

## Browser matrix и accessibility

Настоящий установленный Firefox143.0.3, отдельные normal/reduced/production profiles, WebDriver BiDi без установки пакетов.

- **324 итоговых layout cases PASS**,0page overflow,0проверяемых raw key prefixes,0broken visible aria-describedby references.
-13поверхностей ×6widths(1440/1024/900/768/390/320) ×2themes ×root100/200%=312; ещё12narrow cases Dashboard/assessment ×RU/KK/EN ×2themes.
- Основная матрица языков не Cartesian: RU1440/1024,KK900/390,EN768/320. Дополнительный sweep проверяет все три языка при320/root200. Это не утверждение всех языков на каждом возможном размере/экране.
- Главная, login/register, course detail, Profile, lesson с раскрытымGuide, quiz, Dashboard, metadata/curriculum/assessment, submissions, publication. Native Studio Enter/Escape disclosure/focus и student Studio denial дополнительно PASS.
- Реально просмотрены представительные PNG desktop/light, mobile/dark/root200 и исправленного quiz. Отсутствие overflow не означает автоматически отсутствие любого clipping/touch/AT дефекта.
- Reduced profile действительно сообщает reduce, ASCII без canvas/static, liquid draw count не меняется,320px308/client308. D8.3 reduced keyboard/AI и native zoom200/400% evidence переиспользуется как **предыдущее**, не новый D8.5 прогон. Новая правка проверена при root200; root resize не называется browser zoom.
- Chromium исполняемый файл не найден в проверенных стандартных местах/cache; Playwright-managed Firefox ранее отсутствовал, использован system Firefox. **Chromium BLOCKED**.
- Orca установлен, но xdpyinfo не открывает DISPLAY; настоящий screen reader **BLOCKED**. Нет physical device, полного keyboard native media/confirm UI, реальных live announcements, WCAG сертификации.

В dev guard continuation однажды зарегистрирован `error loading dynamically imported module .../src/pages/Login.jsx` при быстром automated logout/принудительном переходе; в этом профиле оставались вкладки предыдущих helpers. Точная причина не доказана, app fix не вводился. Отдельный clean production profile:9auth/route/account assertionsPASS,0JS errors,0requests на посторонние origins. Четыре `NS_BINDING_ABORTED` API requests при переходах сохранены отдельно и не объявляются server failure. В итоговой324-layout матрице JS errors0. Нельзя утверждать, что во всех промежуточных dev-прогонах консоль была чистой.

## Security и cache

Нативные read-only `frontend_reviewer` и `security_reviewer` действительно запускались через agent_type. Файлы/БД они не меняли, suites/browser сами не запускали. Frontend imports разрешаются; подтверждённых blockers не нашли. Узкую quiz правку frontend reviewer проверил повторно.

**24 реальных HTTP checks PASS**: anonymous/unenrolled lesson/file/submission denial; peer grant denial; разные cookie names/paths для двух grants одного файла; HttpOnly/SameSiteStrict; URL без secret query; bounded206; URL без cookie не даёт доступ; revokeA→A403/B206; revokeB→B403; owner private files/no-store, peer403/404; approved submission lock; disabled issuance; отдельные аккаунты получают собственный /me. Frontend+backend suites дополнительно покрывают lateA/B/session boundaries, role revocation, fingerprints, self-review, quiz idempotency/keys.

| Персональный endpoint | Фактически наблюдалось |
|---|---|
| CourseDetail,LessonDetail,Studio publication | private,no-store + Vary Authorization/Cookie |
| Own certificates | private,no-store |
| /auth/me/, /my/enrollments/, /my/activity/, quiz attempts | Явный Cache-Control отсутствует |

`reviews/views.py` также персонализирует my_review/can_review без явной private/no-store/Vary — source-confirmed, не новый HTTP cache exploit. **Missing headers — F6 defense-in-depth gap, не доказанная утечка.** Межаккаунтной выдачи или shared-cache эксплуатации не наблюдалось. Backend hardening вне этого CSS QA fix; не ослаблены ни access, ни revoke, ни certificate gates.

## Performance и Impeccable

D8.4 row batching/font cache/fallback сохранены; ascii-canvas tests проходят.6 actual RGBA comparisons с0differences изD8.4 являются прежним evidence, не повторным pixel benchmark. ASCII helper/source не менялись. Отклонённый lazy catalog не возвращён, warning threshold не поднят.

Production build: main503.64kB/gzip150.40kB, прежний warning>500kB. Начальный/финальный build успешно выполнены. Новых dependencies нет. Offscreen/hidden/reduced runtime проверен отдельно; это не sustainedFPS, GPU trace, INP, CLS или field Web Vitals. Реальные mobile/slow network/perf budgets остаются открытыми.

Impeccable context и static detector выполнены. Детектор дал12style findings:2grid advisory,7side-tab,3rounded-border. Это не12workflow bugs: optical reflections — геометрия утверждённой скульптуры, quiz stripe — существующий selected state с native input; Course8/старые неактивные landing стили не переписывались. Reading callout accents оставлены в рамках сохранения дизайна. Правок ради подавления detector нет. Контраст regression tests пройдены; реальные D8.3 composited samples переиспользуются с их ограничениями. Busy/status Guide требует AT observation, это неподтверждённый риск, не установленный дефект.

Ограниченная technical quality оценка Impeccable: accessibility3/4,performance3/4,theming3/4,responsive3/4,implementation3/4=15/20. Она описывает проверенную выборку и не является оценкой соответствия WCAG.

## Автоматические команды и результаты

Node24 из существующегоNVM; команды изfrontend:

```sh
node --test --test-isolation=none tests/assignment-submission.test.mjs tests/profile-loading.test.mjs tests/assessment-readability.test.mjs tests/lesson-workspace.test.mjs tests/ai-guide.test.mjs tests/lesson-video.test.mjs tests/lesson-attachments.test.mjs tests/quizzes.test.mjs tests/session-isolation.test.mjs tests/studio-*.test.mjs tests/instructor-studio.test.mjs tests/instructor-permissions.test.mjs tests/accessibility-contrast.test.mjs tests/ascii-canvas.test.mjs tests/ascii-learning.test.mjs tests/motion-feedback.test.mjs tests/upload-accessibility.test.mjs
node --test --test-isolation=none tests/*.test.mjs
npm run lint
npm run build
```

Focused359PASS/0FAIL/0SKIP. Full615PASS/0FAIL/0SKIP. До нового regression test были614PASS, не выданы за итоговый count. Lint0errors/0warnings, buildPASS с указанным warning.

Из root; q — `$PWD/.local-d85-qa-20261209`, абсолютные resolved DB/storage paths проверены до запуска:

```sh
PYTHONPATH="$PWD/.local-d85-qa-20261209:$PWD" DJANGO_SETTINGS_MODULE=test_settings .venv/bin/python manage.py test users.tests courses.tests courses.test_course_cache courses.test_video courses.test_attachments courses.test_ai_guide progress.tests progress.test_enrollment_requests progress.test_assignment_submissions progress.test_selection_maps progress.test_activity quizzes.tests reviews.tests studio certificates.tests certificates.test_pdf --noinput --verbosity 1
PYTHONPATH="$PWD/.local-d85-qa-20261209:$PWD" DJANGO_SETTINGS_MODULE=file_test_settings .venv/bin/python manage.py test courses.test_video courses.test_attachments --noinput --verbosity 1
PYTHONPATH="$PWD/.local-d85-qa-20261209:$PWD" DJANGO_SETTINGS_MODULE=test_settings .venv/bin/python manage.py check
git diff --check
git diff --cached --check
```

Django366total=365PASS/1SKIP/0FAIL,29.022s. Skip — negative missing-renderer case при установленном ReportLab. Дополнительный file-backed streaming32PASS/0FAIL,1.742s; пересекается с основной suite и не прибавляется как32уникальных теста. System check0issues. Production backend не менялся; после CSS исправления повторены frontend suites/lint/build, не выдаём прежний Django run за повторный.

Логи/ошибочные intermediate helper попытки сохраняются в `.local-d85-qa-20261209/`, не в Git. Старые D7.5 helpers потребовали актуальных SaveStatus/data-state, реальных fixture IDs, ожидания progress/scroll и проверки наследуемого :disabled. Эти ошибки harness не исправлялись ослаблением штатных project tests и не считаются app regression.

## Acceptance table / остаточные зависимости

| Статус | Область |
|---|---|
| PASS | Public/student/author/admin synthetic workflow, assessments/history/progress, protected media/ownership, five guards,324layouts, final suites |
| FAIL → FIXED |320EN/root200 compact quiz summary,321→308px; regression и повторная матрицаPASS |
| BLOCKED | Chromium, реальный screen reader/desktop AT |
| NOT TESTED | Реальный Groq, physical mobile/touch, fieldCWV/sustainedFPS, полная manual keyboard/native-media/confirm проверка, реальные Course10 mutating flows |
| OBSERVED, not reproduced in clean production | Единичный dev Login module-import error при automated navigation;0JSerrors в отдельном production smoke |
| OPEN F6 | Явная cache policy части персональных API, production storage/backup/environment/security configuration |
| OPEN F3/testing | Browser helpers зависят от synthetic bootstrap/IDs/control middleware в localQA; чистый clone запускает application/unit suites, но не обещаем one-command full browser E2E без отдельно оформленного portable fixture |

Владелец должен оценить D5/D6/D7/D8 visual evidence и принять ограничения или предоставить согласованное Chromium/AT окружение. F1 — metadata/представление Course10; F2 — отдельные решения об issuer/origin/policy и изолированная выдача; F3 — checkpoint/integration и воспроизводимый QA bootstrap; F4 — только отдельное явное разрешение на публикацию; F5 — отдельно scoped AI Tutor/RAG; F6 — production/security/storage/backups; F7 — HTTPS/deploy. Ничего из F не начато.

## Точный scope D8.5

- `frontend/src/components/LessonQuiz.css` — одна узкая reflow rule.
- `frontend/tests/assessment-readability.test.mjs` — один meaningful structural/SSR regression.
- Этот отчёт и `docs/project-memory/CURRENT_STATE.md`, `docs/project-memory/DECISIONS.md`.
- Выбранные перечисленные ниже synthetic JSON/PNG в `docs/design/screenshots/d85/`.
- `.local-d85-qa-20261209/` — локальные settings/SQLite/media/profiles/helper/log/build/snapshot, всегда исключать из Git.

Остальные изменения являются сохранённой работой D6–D8/пользователя, не новой реализацией D8.5.

## Доказательства и итоговая сохранность

- [Home1440/light](screenshots/d85/home-1440-light.png), [Studio1440/light](screenshots/d85/dashboard-1440-light.png), [lesson320/dark/root200](screenshots/d85/lesson-320-dark-text200.png), [assessment320/dark/root200](screenshots/d85/assessment-320-dark-text200.png).
- [Исходная DOM/TextRange диагностика](screenshots/d85/overflow-before.json), [после исправления](screenshots/d85/overflow-after.json).
- [Контролируемый BEFORE](screenshots/d85/quiz-summary-before-reconstructed-320-en-light-text200.png) явно реконструирует только прежнее CSS rule в том же настоящем браузере; [AFTER](screenshots/d85/quiz-summary-after-320-en-light-text200.png) использует итоговый compiled CSS. [Сравнение](screenshots/d85/quiz-summary-comparison.json) фиксирует321/308→308/308. Это не выдаётся за первоначальный до-изменения screenshot участка: первоначальным before evidence являются DOM measurements.
- [Tests](screenshots/d85/tests-summary.json), [guards](screenshots/d85/guards-final-results.json), [security](screenshots/d85/security-results.json), [синтетическая аттестация](screenshots/d85/final-synthetic-state.json), [production smoke](screenshots/d85/production-results.json).
- [Preservation](screenshots/d85/preservation.json):9971baseline records, missing0, изменения только двух перечисленных CSS/test и двух memory docs. Остальные прежние файлы побайтово сохранены в пределах snapshot. Ignored protected media не входили в полную побайтовую инвентаризацию; тестовые записи/генерация ограничены проверенными QA storage roots.
- РабочаяSQLiteSHA256 `08c1a5333e96a28a5ffae7290666dedcf2a417c9a20042937cb0ed0292566491`, settingsSHA256 `51f5bee5eab4ae1202fe5dbd813e3d22de43389bf228f71a85d51f748c1f3bac`:оба совпадают со стартом. SQLiteintegrity=ok,FKviolations0; Course8published=true,Course10=false.
- Финальный Git:48modified tracked(включая сохранённыйsettings.py),127untracked status entries; index пуст, HEAD/branch прежние. Ни stage, ни commit/push/branch operations не выполнялись.

В старом dev browser runner все324измерения и три финальные assertions сохранены и напечатанPASS, однако позже execsession вернула143 при завершении контура. Этот raw exit не скрыт и не считается чистым exit0. Для окончательного process-level результата отдельно повторена matrix на compiled frontend в новом профиле с явным context.close перед session.end; [Итог compiled matrix](screenshots/d85/matrix-production-results.json):324/324 layouts и3/3 assertions PASS, consoleErrors=[], exit0. [Все измерения](screenshots/d85/layout-matrix-production.json). Повтор завершён до остановки серверов.

Перед ручной проверкой compact quiz: открыть разрешённый synthetic lesson с quiz, EN,320px,root font200%; summary должен оставаться в reading panel, position — на своей строке. Раскрытие карты и current question работают. Не отправлять реальные quiz/assignment ради визуальной приёмки.

Финальная остановка: все7 тестовых портов закрыты; [проверка](screenshots/d85/stopped-ports-final.json). Весь QA завершён, серверы для preview не оставлены работающими.

## Git checkpoint: предложение, не выполненные команды

Обязательное ядро — **98файлов** (79application/tests и19design/docs). Новых обязательных migrations нет: schema применяется штатными существующими migrations в свежей SQLite. Все frontend relative imports разрешаются и build проходит. Каждый core path входит ровно в одну группу.

Evidence отдельно: **243файлов /20110920байт** рекомендованы в Git как JSON/TXT measurements, прямо связанные screenshots и текущая D8.5 выборка. Ещё **328файлов /78595122байт** классифицированы поимённо как полный visual archive, без staging. PNG не являются production media; MP4/WAV/SQLite/settings/.env/node_modules/tempQA не включены. Evidence остаётся синтетическим. Перед фактическим checkpoint владелец может предпочесть внешний verified archive полным сериям.

### A. Application и tests — exact paths

```sh
git add -- \
  courses/test_attachments.py \
  courses/test_video.py \
  frontend/src/components/HomeHero.css \
  frontend/src/components/LessonCourseSidebar.jsx \
  frontend/src/components/LessonQuiz.css \
  frontend/src/components/LessonQuiz.jsx \
  frontend/src/components/ProfileLearningActivity.jsx \
  frontend/src/components/instructor/LessonAttachmentManager.jsx \
  frontend/src/components/instructor/LessonSections.jsx \
  frontend/src/components/instructor/SaveStatus.jsx \
  frontend/src/components/instructor/StudioCourseCollection.jsx \
  frontend/src/components/instructor/StudioDashboard.jsx \
  frontend/src/components/instructor/StudioDraftScope.jsx \
  frontend/src/components/instructor/StudioShared.jsx \
  frontend/src/components/instructor/studio-dashboard.css \
  frontend/src/components/instructor/studio-feedback.css \
  frontend/src/components/instructor/studioDraftContext.js \
  frontend/src/components/instructor/useAssessmentDraft.js \
  frontend/src/components/instructor/useCourseMetadataDraft.js \
  frontend/src/components/instructor/useLessonDraft.js \
  frontend/src/components/instructor/useStudio.js \
  frontend/src/components/landing/AsciiLearning.jsx \
  frontend/src/components/learning/AIGuide.css \
  frontend/src/components/learning/AIGuide.jsx \
  frontend/src/components/learning/AssignmentInstructions.jsx \
  frontend/src/components/learning/AssignmentRubricFeedback.jsx \
  frontend/src/components/learning/AssignmentSubmission.jsx \
  frontend/src/components/learning/assignmentInstructions.css \
  frontend/src/components/learning/mediaLessonReading.css \
  frontend/src/i18n/locales/en.json \
  frontend/src/i18n/locales/kk.json \
  frontend/src/i18n/locales/ru.json \
  frontend/src/pages/LessonView.css \
  frontend/src/pages/LessonView.jsx \
  frontend/src/pages/Profile.css \
  frontend/src/pages/Profile.jsx \
  frontend/src/pages/instructor/Assessment.jsx \
  frontend/src/pages/instructor/CourseEditor.jsx \
  frontend/src/pages/instructor/Curriculum.jsx \
  frontend/src/pages/instructor/Publication.jsx \
  frontend/src/pages/instructor/Submissions.jsx \
  frontend/src/pages/instructor/WordImport.jsx \
  frontend/src/pages/instructor/studio-assessments.css \
  frontend/src/pages/instructor/studio-editors.css \
  frontend/src/pages/instructor/studio-publication.css \
  frontend/src/styles/graphite-landing.css \
  frontend/src/styles/liquid-surfaces.css \
  frontend/src/styles/v2-tokens.css \
  frontend/src/utils/asciiCanvas.js \
  frontend/src/utils/profileLoading.js \
  frontend/src/utils/studioAssessmentDraft.js \
  frontend/src/utils/studioCourseDraft.js \
  frontend/src/utils/studioPublication.js \
  frontend/src/utils/studioSaveFeedback.js \
  frontend/tests/accessibility-contrast.test.mjs \
  frontend/tests/ai-guide.test.mjs \
  frontend/tests/ascii-canvas.test.mjs \
  frontend/tests/assessment-readability.test.mjs \
  frontend/tests/assignment-review.test.mjs \
  frontend/tests/assignment-submission.test.mjs \
  frontend/tests/browser/microinteractions-runtime.mjs \
  frontend/tests/browser/reflow-accessibility-runtime.mjs \
  frontend/tests/browser/studio-assessment-runtime.mjs \
  frontend/tests/browser/studio-dashboard-runtime.mjs \
  frontend/tests/browser/studio-integrated-runtime.mjs \
  frontend/tests/browser/studio-publication-runtime.mjs \
  frontend/tests/lesson-workspace.test.mjs \
  frontend/tests/motion-feedback.test.mjs \
  frontend/tests/profile-loading.test.mjs \
  frontend/tests/studio-assessment-draft.test.mjs \
  frontend/tests/studio-assignment-authoring.test.mjs \
  frontend/tests/studio-course-draft.test.mjs \
  frontend/tests/studio-dashboard-actions.test.mjs \
  frontend/tests/studio-dashboard-i18n.test.mjs \
  frontend/tests/studio-editor-ux.test.mjs \
  frontend/tests/studio-publication-readiness.test.mjs \
  frontend/tests/studio-publication-state.test.mjs \
  frontend/tests/upload-accessibility.test.mjs \
  studio/test_publication_d74.py
```

### B. Design и документы — exact paths

```sh
git add -- \
  DESIGN.md \
  docs/design/D6_INTEGRATED_QA.md \
  docs/design/D8_1_REFLOW_ACCESSIBILITY.md \
  docs/design/D8_2_MICROINTERACTIONS.md \
  docs/design/D8_3_ACCESSIBILITY_QA.md \
  docs/design/D8_4_PERFORMANCE.md \
  docs/design/D8_5_FINAL_REGRESSION.md \
  docs/design/D8_BASELINE_AUDIT.md \
  docs/design/MOTION_REFERENCES.md \
  docs/instructor-studio/d7-1-dashboard-ux.md \
  docs/instructor-studio/d7-1-visual-hotfix.md \
  docs/instructor-studio/d7-2a-course-metadata-draft.md \
  docs/instructor-studio/d7-2b-course-curriculum-ux.md \
  docs/instructor-studio/d7-3-assessment-review-ux.md \
  docs/instructor-studio/d7-4-publication-readiness-permissions.md \
  docs/instructor-studio/d7-5-integrated-qa.md \
  docs/project-memory/CURRENT_STATE.md \
  docs/project-memory/DECISIONS.md \
  docs/project-memory/ROADMAP.md
```

Предлагаемые сообщения (не commits): `feat: finalize learning and instructor workspace reliability`; `docs: record D-phase regression acceptance and checkpoint scope`; отдельный optional evidence checkpoint только после owner review. Ни одна команда не выполнена.

### C. Evidence: индивидуальная классификация

Для строк GIT ниже допускается только явный path из таблицы; ARCHIVE_ONLY не staging candidate. Все существующие файлы сохраняются независимо от классификации.

| Path | Bytes | Решение | Назначение |
|---|---:|---|---|
| `docs/design/screenshots/d66/before.png` | 91066 | GIT | Synthetic measured evidence / explicit report link |
| `docs/design/screenshots/d66/browser-results.json` | 6517 | GIT | Synthetic measured evidence / explicit report link |
| `docs/design/screenshots/d66/final-assignment-320-en-text200.png` | 76750 | GIT | Synthetic measured evidence / explicit report link |
| `docs/design/screenshots/d66/final-pages.json` | 142 | GIT | Synthetic measured evidence / explicit report link |
| `docs/design/screenshots/d66/final-profile-320-en-text200.png` | 131377 | GIT | Synthetic measured evidence / explicit report link |
| `docs/design/screenshots/d66/overflow-before.json` | 934 | GIT | Synthetic measured evidence / explicit report link |
| `docs/design/screenshots/d80/assessment-1440-ru-dark-normal.png` | 313791 | ARCHIVE_ONLY | Full visual archive; no application dependency or direct Markdown file link |
| `docs/design/screenshots/d80/assessment-390-ru-dark-normal.png` | 151898 | ARCHIVE_ONLY | Full visual archive; no application dependency or direct Markdown file link |
| `docs/design/screenshots/d80/assessment-390-ru-dark-text200.png` | 151818 | GIT | Synthetic measured evidence / explicit report link |
| `docs/design/screenshots/d80/build-chunks.json` | 3000 | GIT | Synthetic measured evidence / explicit report link |
| `docs/design/screenshots/d80/catalog-1440-ru-dark-normal.png` | 409633 | ARCHIVE_ONLY | Full visual archive; no application dependency or direct Markdown file link |
| `docs/design/screenshots/d80/catalog-390-ru-dark-normal.png` | 162820 | GIT | Synthetic measured evidence / explicit report link |
| `docs/design/screenshots/d80/catalog-390-ru-dark-text200.png` | 177889 | ARCHIVE_ONLY | Full visual archive; no application dependency or direct Markdown file link |
| `docs/design/screenshots/d80/catalog-empty-390.png` | 154554 | GIT | Synthetic measured evidence / explicit report link |
| `docs/design/screenshots/d80/catalog-empty.json` | 609 | GIT | Synthetic measured evidence / explicit report link |
| `docs/design/screenshots/d80/catalog-loading-1440.png` | 266761 | GIT | Synthetic measured evidence / explicit report link |
| `docs/design/screenshots/d80/catalog-server-error-1440.png` | 324945 | GIT | Synthetic measured evidence / explicit report link |
| `docs/design/screenshots/d80/course-1440-ru-dark-normal.png` | 401382 | GIT | Synthetic measured evidence / explicit report link |
| `docs/design/screenshots/d80/course-390-ru-dark-normal.png` | 174895 | ARCHIVE_ONLY | Full visual archive; no application dependency or direct Markdown file link |
| `docs/design/screenshots/d80/course-390-ru-dark-text200.png` | 177958 | ARCHIVE_ONLY | Full visual archive; no application dependency or direct Markdown file link |
| `docs/design/screenshots/d80/course-not-found-390.png` | 93392 | ARCHIVE_ONLY | Full visual archive; no application dependency or direct Markdown file link |
| `docs/design/screenshots/d80/curriculum-1440-ru-dark-normal.png` | 401376 | ARCHIVE_ONLY | Full visual archive; no application dependency or direct Markdown file link |
| `docs/design/screenshots/d80/curriculum-390-ru-dark-normal.png` | 189843 | ARCHIVE_ONLY | Full visual archive; no application dependency or direct Markdown file link |
| `docs/design/screenshots/d80/curriculum-390-ru-dark-text200.png` | 177492 | ARCHIVE_ONLY | Full visual archive; no application dependency or direct Markdown file link |
| `docs/design/screenshots/d80/dashboard-1440-ru-dark-normal.png` | 416570 | GIT | Synthetic measured evidence / explicit report link |
| `docs/design/screenshots/d80/dashboard-390-ru-dark-normal.png` | 184913 | ARCHIVE_ONLY | Full visual archive; no application dependency or direct Markdown file link |
| `docs/design/screenshots/d80/dashboard-390-ru-dark-text200.png` | 182383 | ARCHIVE_ONLY | Full visual archive; no application dependency or direct Markdown file link |
| `docs/design/screenshots/d80/evidence-inventory.json` | 11460 | GIT | Synthetic measured evidence / explicit report link |
| `docs/design/screenshots/d80/footer-390-ru-text200.png` | 170629 | GIT | Synthetic measured evidence / explicit report link |
| `docs/design/screenshots/d80/footer.json` | 487 | GIT | Synthetic measured evidence / explicit report link |
| `docs/design/screenshots/d80/guide-1440-ru-dark-normal.png` | 280891 | ARCHIVE_ONLY | Full visual archive; no application dependency or direct Markdown file link |
| `docs/design/screenshots/d80/guide-390-ru-dark-normal.png` | 105976 | GIT | Synthetic measured evidence / explicit report link |
| `docs/design/screenshots/d80/guide-390-ru-dark-text200.png` | 107468 | ARCHIVE_ONLY | Full visual archive; no application dependency or direct Markdown file link |
| `docs/design/screenshots/d80/home-1440-ru-dark-normal.png` | 491092 | GIT | Synthetic measured evidence / explicit report link |
| `docs/design/screenshots/d80/home-390-ru-dark-normal.png` | 200405 | ARCHIVE_ONLY | Full visual archive; no application dependency or direct Markdown file link |
| `docs/design/screenshots/d80/home-390-ru-dark-text200.png` | 196966 | ARCHIVE_ONLY | Full visual archive; no application dependency or direct Markdown file link |
| `docs/design/screenshots/d80/home-reduced-390-ru-text200.png` | 173468 | GIT | Synthetic measured evidence / explicit report link |
| `docs/design/screenshots/d80/home-text200-diagnostic.json` | 2264 | GIT | Synthetic measured evidence / explicit report link |
| `docs/design/screenshots/d80/impeccable-detect.json` | 5935 | GIT | Synthetic measured evidence / explicit report link |
| `docs/design/screenshots/d80/interaction-results.json` | 200 | GIT | Synthetic measured evidence / explicit report link |
| `docs/design/screenshots/d80/keyboard-login.json` | 525 | GIT | Synthetic measured evidence / explicit report link |
| `docs/design/screenshots/d80/layout-results.json` | 105878 | GIT | Synthetic measured evidence / explicit report link |
| `docs/design/screenshots/d80/lesson-1440-ru-dark-normal.png` | 259625 | ARCHIVE_ONLY | Full visual archive; no application dependency or direct Markdown file link |
| `docs/design/screenshots/d80/lesson-390-ru-dark-normal.png` | 82746 | GIT | Synthetic measured evidence / explicit report link |
| `docs/design/screenshots/d80/lesson-390-ru-dark-text200.png` | 88817 | ARCHIVE_ONLY | Full visual archive; no application dependency or direct Markdown file link |
| `docs/design/screenshots/d80/login-1440-ru-dark-normal.png` | 486773 | ARCHIVE_ONLY | Full visual archive; no application dependency or direct Markdown file link |
| `docs/design/screenshots/d80/login-390-ru-dark-normal.png` | 177661 | GIT | Synthetic measured evidence / explicit report link |
| `docs/design/screenshots/d80/login-390-ru-dark-text200.png` | 182081 | ARCHIVE_ONLY | Full visual archive; no application dependency or direct Markdown file link |
| `docs/design/screenshots/d80/metadata-1440-ru-dark-normal.png` | 392129 | ARCHIVE_ONLY | Full visual archive; no application dependency or direct Markdown file link |
| `docs/design/screenshots/d80/metadata-390-ru-dark-normal.png` | 181400 | ARCHIVE_ONLY | Full visual archive; no application dependency or direct Markdown file link |
| `docs/design/screenshots/d80/metadata-390-ru-dark-text200.png` | 178972 | ARCHIVE_ONLY | Full visual archive; no application dependency or direct Markdown file link |
| `docs/design/screenshots/d80/native-zoom.json` | 163 | GIT | Synthetic measured evidence / explicit report link |
| `docs/design/screenshots/d80/network-paths.json` | 148249 | GIT | Synthetic measured evidence / explicit report link |
| `docs/design/screenshots/d80/performance.json` | 316 | GIT | Synthetic measured evidence / explicit report link |
| `docs/design/screenshots/d80/profile-1440-ru-dark-normal.png` | 334316 | ARCHIVE_ONLY | Full visual archive; no application dependency or direct Markdown file link |
| `docs/design/screenshots/d80/profile-390-ru-dark-normal.png` | 158483 | GIT | Synthetic measured evidence / explicit report link |
| `docs/design/screenshots/d80/profile-390-ru-dark-text200.png` | 175944 | ARCHIVE_ONLY | Full visual archive; no application dependency or direct Markdown file link |
| `docs/design/screenshots/d80/publication-1440-ru-dark-normal.png` | 416548 | ARCHIVE_ONLY | Full visual archive; no application dependency or direct Markdown file link |
| `docs/design/screenshots/d80/publication-390-ru-dark-normal.png` | 179207 | ARCHIVE_ONLY | Full visual archive; no application dependency or direct Markdown file link |
| `docs/design/screenshots/d80/publication-390-ru-dark-text200.png` | 177588 | ARCHIVE_ONLY | Full visual archive; no application dependency or direct Markdown file link |
| `docs/design/screenshots/d80/register-1440-ru-dark-normal.png` | 504393 | ARCHIVE_ONLY | Full visual archive; no application dependency or direct Markdown file link |
| `docs/design/screenshots/d80/register-390-ru-dark-normal.png` | 185532 | GIT | Synthetic measured evidence / explicit report link |
| `docs/design/screenshots/d80/register-390-ru-dark-text200.png` | 189474 | ARCHIVE_ONLY | Full visual archive; no application dependency or direct Markdown file link |
| `docs/design/screenshots/d80/review-1440-ru-dark-normal.png` | 331009 | ARCHIVE_ONLY | Full visual archive; no application dependency or direct Markdown file link |
| `docs/design/screenshots/d80/review-390-ru-dark-normal.png` | 149866 | ARCHIVE_ONLY | Full visual archive; no application dependency or direct Markdown file link |
| `docs/design/screenshots/d80/review-390-ru-dark-text200.png` | 146188 | ARCHIVE_ONLY | Full visual archive; no application dependency or direct Markdown file link |
| `docs/design/screenshots/d80/runtime-errors.json` | 233 | GIT | Synthetic measured evidence / explicit report link |
| `docs/design/screenshots/d80/runtime-recheck.json` | 449 | GIT | Synthetic measured evidence / explicit report link |
| `docs/design/screenshots/d80/states.json` | 302 | GIT | Synthetic measured evidence / explicit report link |
| `docs/design/screenshots/d80/token-contrast.json` | 842 | GIT | Synthetic measured evidence / explicit report link |
| `docs/design/screenshots/d81/after-course-1440-dark-100.png` | 399788 | ARCHIVE_ONLY | Full visual archive; no application dependency or direct Markdown file link |
| `docs/design/screenshots/d81/after-course-1440-light-100.png` | 336685 | ARCHIVE_ONLY | Full visual archive; no application dependency or direct Markdown file link |
| `docs/design/screenshots/d81/after-course-320-light-200.png` | 145990 | ARCHIVE_ONLY | Full visual archive; no application dependency or direct Markdown file link |
| `docs/design/screenshots/d81/after-course-390-dark-200.png` | 173440 | ARCHIVE_ONLY | Full visual archive; no application dependency or direct Markdown file link |
| `docs/design/screenshots/d81/after-course-footer-1440-dark-100.png` | 361342 | ARCHIVE_ONLY | Full visual archive; no application dependency or direct Markdown file link |
| `docs/design/screenshots/d81/after-course-footer-1440-light-100.png` | 306272 | ARCHIVE_ONLY | Full visual archive; no application dependency or direct Markdown file link |
| `docs/design/screenshots/d81/after-course-footer-320-light-200.png` | 140261 | ARCHIVE_ONLY | Full visual archive; no application dependency or direct Markdown file link |
| `docs/design/screenshots/d81/after-course-footer-390-dark-200.png` | 183741 | ARCHIVE_ONLY | Full visual archive; no application dependency or direct Markdown file link |
| `docs/design/screenshots/d81/after-home-1440-dark-100.png` | 457202 | ARCHIVE_ONLY | Full visual archive; no application dependency or direct Markdown file link |
| `docs/design/screenshots/d81/after-home-1440-dark-normal.png` | 495167 | ARCHIVE_ONLY | Full visual archive; no application dependency or direct Markdown file link |
| `docs/design/screenshots/d81/after-home-1440-light-100.png` | 431287 | ARCHIVE_ONLY | Full visual archive; no application dependency or direct Markdown file link |
| `docs/design/screenshots/d81/after-home-1440-light-normal.png` | 427166 | ARCHIVE_ONLY | Full visual archive; no application dependency or direct Markdown file link |
| `docs/design/screenshots/d81/after-home-320-light-200.png` | 151873 | ARCHIVE_ONLY | Full visual archive; no application dependency or direct Markdown file link |
| `docs/design/screenshots/d81/after-home-320-light-text200.png` | 145035 | ARCHIVE_ONLY | Full visual archive; no application dependency or direct Markdown file link |
| `docs/design/screenshots/d81/after-home-390-dark-200.png` | 196326 | ARCHIVE_ONLY | Full visual archive; no application dependency or direct Markdown file link |
| `docs/design/screenshots/d81/after-home-390-dark-text200.png` | 191717 | ARCHIVE_ONLY | Full visual archive; no application dependency or direct Markdown file link |
| `docs/design/screenshots/d81/after-home-footer-1440-dark-100.png` | 393548 | ARCHIVE_ONLY | Full visual archive; no application dependency or direct Markdown file link |
| `docs/design/screenshots/d81/after-home-footer-1440-light-100.png` | 329003 | ARCHIVE_ONLY | Full visual archive; no application dependency or direct Markdown file link |
| `docs/design/screenshots/d81/after-home-footer-320-light-200.png` | 139941 | ARCHIVE_ONLY | Full visual archive; no application dependency or direct Markdown file link |
| `docs/design/screenshots/d81/after-home-footer-390-dark-200.png` | 183642 | ARCHIVE_ONLY | Full visual archive; no application dependency or direct Markdown file link |
| `docs/design/screenshots/d81/after-lesson-1440-dark-100.png` | 268378 | ARCHIVE_ONLY | Full visual archive; no application dependency or direct Markdown file link |
| `docs/design/screenshots/d81/after-lesson-1440-light-100.png` | 247259 | ARCHIVE_ONLY | Full visual archive; no application dependency or direct Markdown file link |
| `docs/design/screenshots/d81/after-lesson-320-light-200.png` | 94704 | ARCHIVE_ONLY | Full visual archive; no application dependency or direct Markdown file link |
| `docs/design/screenshots/d81/after-lesson-390-dark-200.png` | 106066 | ARCHIVE_ONLY | Full visual archive; no application dependency or direct Markdown file link |
| `docs/design/screenshots/d81/after-lesson-footer-1440-dark-100.png` | 335166 | ARCHIVE_ONLY | Full visual archive; no application dependency or direct Markdown file link |
| `docs/design/screenshots/d81/after-lesson-footer-1440-light-100.png` | 288888 | ARCHIVE_ONLY | Full visual archive; no application dependency or direct Markdown file link |
| `docs/design/screenshots/d81/after-lesson-footer-320-light-200.png` | 137632 | ARCHIVE_ONLY | Full visual archive; no application dependency or direct Markdown file link |
| `docs/design/screenshots/d81/after-lesson-footer-390-dark-200.png` | 176872 | ARCHIVE_ONLY | Full visual archive; no application dependency or direct Markdown file link |
| `docs/design/screenshots/d81/after-reduced-390-dark-200.png` | 158511 | ARCHIVE_ONLY | Full visual archive; no application dependency or direct Markdown file link |
| `docs/design/screenshots/d81/after-smoke.json` | 1050 | GIT | Synthetic measured evidence / explicit report link |
| `docs/design/screenshots/d81/after-studio-1440-dark-100.png` | 392144 | ARCHIVE_ONLY | Full visual archive; no application dependency or direct Markdown file link |
| `docs/design/screenshots/d81/after-studio-1440-dark-normal.png` | 331868 | ARCHIVE_ONLY | Full visual archive; no application dependency or direct Markdown file link |
| `docs/design/screenshots/d81/after-studio-1440-light-100.png` | 331250 | ARCHIVE_ONLY | Full visual archive; no application dependency or direct Markdown file link |
| `docs/design/screenshots/d81/after-studio-1440-light-normal.png` | 281761 | ARCHIVE_ONLY | Full visual archive; no application dependency or direct Markdown file link |
| `docs/design/screenshots/d81/after-studio-320-light-200.png` | 141382 | ARCHIVE_ONLY | Full visual archive; no application dependency or direct Markdown file link |
| `docs/design/screenshots/d81/after-studio-320-light-text200.png` | 137058 | ARCHIVE_ONLY | Full visual archive; no application dependency or direct Markdown file link |
| `docs/design/screenshots/d81/after-studio-390-dark-200.png` | 170260 | ARCHIVE_ONLY | Full visual archive; no application dependency or direct Markdown file link |
| `docs/design/screenshots/d81/after-studio-390-dark-text200.png` | 179306 | ARCHIVE_ONLY | Full visual archive; no application dependency or direct Markdown file link |
| `docs/design/screenshots/d81/after-studio-footer-1440-dark-100.png` | 333875 | ARCHIVE_ONLY | Full visual archive; no application dependency or direct Markdown file link |
| `docs/design/screenshots/d81/after-studio-footer-1440-light-100.png` | 283470 | ARCHIVE_ONLY | Full visual archive; no application dependency or direct Markdown file link |
| `docs/design/screenshots/d81/after-studio-footer-320-light-200.png` | 137160 | ARCHIVE_ONLY | Full visual archive; no application dependency or direct Markdown file link |
| `docs/design/screenshots/d81/after-studio-footer-390-dark-200.png` | 179704 | ARCHIVE_ONLY | Full visual archive; no application dependency or direct Markdown file link |
| `docs/design/screenshots/d81/after-studio-uploads-320-dark-200.png` | 109515 | ARCHIVE_ONLY | Full visual archive; no application dependency or direct Markdown file link |
| `docs/design/screenshots/d81/after-studio-uploads-320-light-200.png` | 104829 | ARCHIVE_ONLY | Full visual archive; no application dependency or direct Markdown file link |
| `docs/design/screenshots/d81/after-studio-uploads-390-dark-200.png` | 119014 | ARCHIVE_ONLY | Full visual archive; no application dependency or direct Markdown file link |
| `docs/design/screenshots/d81/after-studio-uploads-390-light-200.png` | 111454 | ARCHIVE_ONLY | Full visual archive; no application dependency or direct Markdown file link |
| `docs/design/screenshots/d81/after-word-upload-320-dark-200.png` | 154755 | ARCHIVE_ONLY | Full visual archive; no application dependency or direct Markdown file link |
| `docs/design/screenshots/d81/after-word-upload-320-light-200.png` | 143665 | ARCHIVE_ONLY | Full visual archive; no application dependency or direct Markdown file link |
| `docs/design/screenshots/d81/after-word-upload-390-dark-200.png` | 172559 | ARCHIVE_ONLY | Full visual archive; no application dependency or direct Markdown file link |
| `docs/design/screenshots/d81/after-word-upload-390-light-200.png` | 158172 | ARCHIVE_ONLY | Full visual archive; no application dependency or direct Markdown file link |
| `docs/design/screenshots/d81/before-home-1440-dark-normal.png` | 497114 | ARCHIVE_ONLY | Full visual archive; no application dependency or direct Markdown file link |
| `docs/design/screenshots/d81/before-home-1440-light-normal.png` | 433808 | ARCHIVE_ONLY | Full visual archive; no application dependency or direct Markdown file link |
| `docs/design/screenshots/d81/before-home-320-light-text200.png` | 154430 | ARCHIVE_ONLY | Full visual archive; no application dependency or direct Markdown file link |
| `docs/design/screenshots/d81/before-home-390-dark-text200.png` | 189418 | ARCHIVE_ONLY | Full visual archive; no application dependency or direct Markdown file link |
| `docs/design/screenshots/d81/before-studio-1440-dark-normal.png` | 331763 | ARCHIVE_ONLY | Full visual archive; no application dependency or direct Markdown file link |
| `docs/design/screenshots/d81/before-studio-1440-light-normal.png` | 280604 | ARCHIVE_ONLY | Full visual archive; no application dependency or direct Markdown file link |
| `docs/design/screenshots/d81/before-studio-320-light-text200.png` | 139492 | ARCHIVE_ONLY | Full visual archive; no application dependency or direct Markdown file link |
| `docs/design/screenshots/d81/before-studio-390-dark-text200.png` | 185462 | ARCHIVE_ONLY | Full visual archive; no application dependency or direct Markdown file link |
| `docs/design/screenshots/d81/before.json` | 7436 | GIT | Synthetic measured evidence / explicit report link |
| `docs/design/screenshots/d81/matrix.json` | 236032 | GIT | Synthetic measured evidence / explicit report link |
| `docs/design/screenshots/d81/reduced.json` | 125 | GIT | Synthetic measured evidence / explicit report link |
| `docs/design/screenshots/d81/upload-matrix.json` | 39962 | GIT | Synthetic measured evidence / explicit report link |
| `docs/design/screenshots/d81/upload-runtime.json` | 491 | GIT | Synthetic measured evidence / explicit report link |
| `docs/design/screenshots/d82/01-clean.json` | 860 | GIT | Synthetic measured evidence / explicit report link |
| `docs/design/screenshots/d82/01-clean.png` | 343335 | ARCHIVE_ONLY | Full visual archive; no application dependency or direct Markdown file link |
| `docs/design/screenshots/d82/02-dirty.json` | 919 | GIT | Synthetic measured evidence / explicit report link |
| `docs/design/screenshots/d82/02-dirty.png` | 345918 | ARCHIVE_ONLY | Full visual archive; no application dependency or direct Markdown file link |
| `docs/design/screenshots/d82/03-saving.json` | 279 | GIT | Synthetic measured evidence / explicit report link |
| `docs/design/screenshots/d82/03-saving.png` | 340762 | ARCHIVE_ONLY | Full visual archive; no application dependency or direct Markdown file link |
| `docs/design/screenshots/d82/04-save-error.json` | 344 | GIT | Synthetic measured evidence / explicit report link |
| `docs/design/screenshots/d82/04-save-error.png` | 340586 | ARCHIVE_ONLY | Full visual archive; no application dependency or direct Markdown file link |
| `docs/design/screenshots/d82/05-retry-saved.json` | 279 | GIT | Synthetic measured evidence / explicit report link |
| `docs/design/screenshots/d82/05-retry-saved.png` | 348900 | ARCHIVE_ONLY | Full visual archive; no application dependency or direct Markdown file link |
| `docs/design/screenshots/d82/06-guide-open.json` | 61 | GIT | Synthetic measured evidence / explicit report link |
| `docs/design/screenshots/d82/06-guide-open.png` | 242822 | ARCHIVE_ONLY | Full visual archive; no application dependency or direct Markdown file link |
| `docs/design/screenshots/d82/07-completion-failed.json` | 220 | GIT | Synthetic measured evidence / explicit report link |
| `docs/design/screenshots/d82/07-completion-failed.png` | 265974 | ARCHIVE_ONLY | Full visual archive; no application dependency or direct Markdown file link |
| `docs/design/screenshots/d82/08-completion-confirmed.json` | 124 | GIT | Synthetic measured evidence / explicit report link |
| `docs/design/screenshots/d82/08-completion-confirmed.png` | 270049 | ARCHIVE_ONLY | Full visual archive; no application dependency or direct Markdown file link |
| `docs/design/screenshots/d82/before-save-dirty-success-conflict.png` | 395107 | ARCHIVE_ONLY | Full visual archive; no application dependency or direct Markdown file link |
| `docs/design/screenshots/d82/before.json` | 155 | GIT | Synthetic measured evidence / explicit report link |
| `docs/design/screenshots/d82/console.json` | 256 | GIT | Synthetic measured evidence / explicit report link |
| `docs/design/screenshots/d82/font-recheck.json` | 278 | GIT | Synthetic measured evidence / explicit report link |
| `docs/design/screenshots/d82/interactions.json` | 670 | GIT | Synthetic measured evidence / explicit report link |
| `docs/design/screenshots/d82/matrix-assessment-1440-dark-100.png` | 391957 | ARCHIVE_ONLY | Full visual archive; no application dependency or direct Markdown file link |
| `docs/design/screenshots/d82/matrix-assessment-1440-light-100.png` | 340895 | ARCHIVE_ONLY | Full visual archive; no application dependency or direct Markdown file link |
| `docs/design/screenshots/d82/matrix-assessment-320-light-200.png` | 137110 | ARCHIVE_ONLY | Full visual archive; no application dependency or direct Markdown file link |
| `docs/design/screenshots/d82/matrix-assessment-390-dark-200.png` | 168838 | ARCHIVE_ONLY | Full visual archive; no application dependency or direct Markdown file link |
| `docs/design/screenshots/d82/matrix-lesson-1440-dark-100.png` | 280938 | ARCHIVE_ONLY | Full visual archive; no application dependency or direct Markdown file link |
| `docs/design/screenshots/d82/matrix-lesson-1440-light-100.png` | 251698 | ARCHIVE_ONLY | Full visual archive; no application dependency or direct Markdown file link |
| `docs/design/screenshots/d82/matrix-lesson-320-light-200.png` | 95628 | ARCHIVE_ONLY | Full visual archive; no application dependency or direct Markdown file link |
| `docs/design/screenshots/d82/matrix-lesson-390-dark-200.png` | 108107 | ARCHIVE_ONLY | Full visual archive; no application dependency or direct Markdown file link |
| `docs/design/screenshots/d82/matrix-metadata-1440-dark-100.png` | 380436 | ARCHIVE_ONLY | Full visual archive; no application dependency or direct Markdown file link |
| `docs/design/screenshots/d82/matrix-metadata-1440-light-100.png` | 319693 | ARCHIVE_ONLY | Full visual archive; no application dependency or direct Markdown file link |
| `docs/design/screenshots/d82/matrix-metadata-320-light-200.png` | 134759 | ARCHIVE_ONLY | Full visual archive; no application dependency or direct Markdown file link |
| `docs/design/screenshots/d82/matrix-metadata-390-dark-200.png` | 170835 | ARCHIVE_ONLY | Full visual archive; no application dependency or direct Markdown file link |
| `docs/design/screenshots/d82/matrix.json` | 39134 | GIT | Synthetic measured evidence / explicit report link |
| `docs/design/screenshots/d82/motion/normal/00-closed.png` | 72677 | ARCHIVE_ONLY | Full visual archive; no application dependency or direct Markdown file link |
| `docs/design/screenshots/d82/motion/normal/01-closed-focus-restored.png` | 75859 | ARCHIVE_ONLY | Full visual archive; no application dependency or direct Markdown file link |
| `docs/design/screenshots/d82/motion/normal/filmstrip.png` | 220702 | ARCHIVE_ONLY | Full visual archive; no application dependency or direct Markdown file link |
| `docs/design/screenshots/d82/motion/normal/index.html` | 538 | ARCHIVE_ONLY | Full visual archive; no application dependency or direct Markdown file link |
| `docs/design/screenshots/d82/motion/normal/open-000.png` | 90621 | ARCHIVE_ONLY | Full visual archive; no application dependency or direct Markdown file link |
| `docs/design/screenshots/d82/motion/normal/open-060.png` | 93620 | ARCHIVE_ONLY | Full visual archive; no application dependency or direct Markdown file link |
| `docs/design/screenshots/d82/motion/normal/open-120.png` | 96276 | ARCHIVE_ONLY | Full visual archive; no application dependency or direct Markdown file link |
| `docs/design/screenshots/d82/motion/normal/open-180.png` | 96997 | ARCHIVE_ONLY | Full visual archive; no application dependency or direct Markdown file link |
| `docs/design/screenshots/d82/motion/normal/report.json` | 2255 | GIT | Synthetic measured evidence / explicit report link |
| `docs/design/screenshots/d82/motion/reduced/00-closed.png` | 63894 | ARCHIVE_ONLY | Full visual archive; no application dependency or direct Markdown file link |
| `docs/design/screenshots/d82/motion/reduced/01-closed-focus-restored.png` | 72357 | ARCHIVE_ONLY | Full visual archive; no application dependency or direct Markdown file link |
| `docs/design/screenshots/d82/motion/reduced/filmstrip.png` | 95411 | ARCHIVE_ONLY | Full visual archive; no application dependency or direct Markdown file link |
| `docs/design/screenshots/d82/motion/reduced/index.html` | 538 | ARCHIVE_ONLY | Full visual archive; no application dependency or direct Markdown file link |
| `docs/design/screenshots/d82/motion/reduced/open-000.png` | 94816 | ARCHIVE_ONLY | Full visual archive; no application dependency or direct Markdown file link |
| `docs/design/screenshots/d82/motion/reduced/open-060.png` | 94816 | ARCHIVE_ONLY | Full visual archive; no application dependency or direct Markdown file link |
| `docs/design/screenshots/d82/motion/reduced/open-120.png` | 94816 | ARCHIVE_ONLY | Full visual archive; no application dependency or direct Markdown file link |
| `docs/design/screenshots/d82/motion/reduced/open-180.png` | 94816 | ARCHIVE_ONLY | Full visual archive; no application dependency or direct Markdown file link |
| `docs/design/screenshots/d82/motion/reduced/report.json` | 2617 | GIT | Synthetic measured evidence / explicit report link |
| `docs/design/screenshots/d82/overflow-diagnosis.json` | 127 | GIT | Synthetic measured evidence / explicit report link |
| `docs/design/screenshots/d82/overflow-guide-before.png` | 76987 | ARCHIVE_ONLY | Full visual archive; no application dependency or direct Markdown file link |
| `docs/design/screenshots/d82/overflow-texts.json` | 1157 | GIT | Synthetic measured evidence / explicit report link |
| `docs/design/screenshots/d82/reduced-feedback.json` | 136 | GIT | Synthetic measured evidence / explicit report link |
| `docs/design/screenshots/d82/save-error-320-reduced.png` | 134262 | ARCHIVE_ONLY | Full visual archive; no application dependency or direct Markdown file link |
| `docs/design/screenshots/d83/after-home-light.png` | 428655 | ARCHIVE_ONLY | Full visual archive; no application dependency or direct Markdown file link |
| `docs/design/screenshots/d83/after-stage-background-0.png` | 421655 | ARCHIVE_ONLY | Full visual archive; no application dependency or direct Markdown file link |
| `docs/design/screenshots/d83/after-stage-background-1.png` | 422679 | ARCHIVE_ONLY | Full visual archive; no application dependency or direct Markdown file link |
| `docs/design/screenshots/d83/after-stage-background-2.png` | 422429 | ARCHIVE_ONLY | Full visual archive; no application dependency or direct Markdown file link |
| `docs/design/screenshots/d83/after-stage-background-3.png` | 422055 | ARCHIVE_ONLY | Full visual archive; no application dependency or direct Markdown file link |
| `docs/design/screenshots/d83/after-stage-background-4.png` | 421857 | ARCHIVE_ONLY | Full visual archive; no application dependency or direct Markdown file link |
| `docs/design/screenshots/d83/after-stage-repeat.json` | 367 | GIT | Synthetic measured evidence / explicit report link |
| `docs/design/screenshots/d83/background-assessment-dark.png` | 272887 | ARCHIVE_ONLY | Full visual archive; no application dependency or direct Markdown file link |
| `docs/design/screenshots/d83/background-assessment-light.png` | 218550 | ARCHIVE_ONLY | Full visual archive; no application dependency or direct Markdown file link |
| `docs/design/screenshots/d83/background-assignment-dark.png` | 185587 | ARCHIVE_ONLY | Full visual archive; no application dependency or direct Markdown file link |
| `docs/design/screenshots/d83/background-assignment-light.png` | 153333 | ARCHIVE_ONLY | Full visual archive; no application dependency or direct Markdown file link |
| `docs/design/screenshots/d83/background-course-dark.png` | 304299 | ARCHIVE_ONLY | Full visual archive; no application dependency or direct Markdown file link |
| `docs/design/screenshots/d83/background-course-light.png` | 235186 | ARCHIVE_ONLY | Full visual archive; no application dependency or direct Markdown file link |
| `docs/design/screenshots/d83/background-curriculum-dark.png` | 269532 | ARCHIVE_ONLY | Full visual archive; no application dependency or direct Markdown file link |
| `docs/design/screenshots/d83/background-curriculum-light.png` | 217825 | ARCHIVE_ONLY | Full visual archive; no application dependency or direct Markdown file link |
| `docs/design/screenshots/d83/background-dashboard-dark.png` | 290486 | ARCHIVE_ONLY | Full visual archive; no application dependency or direct Markdown file link |
| `docs/design/screenshots/d83/background-dashboard-light.png` | 228967 | ARCHIVE_ONLY | Full visual archive; no application dependency or direct Markdown file link |
| `docs/design/screenshots/d83/background-editor-dark.png` | 281414 | ARCHIVE_ONLY | Full visual archive; no application dependency or direct Markdown file link |
| `docs/design/screenshots/d83/background-editor-light.png` | 220757 | ARCHIVE_ONLY | Full visual archive; no application dependency or direct Markdown file link |
| `docs/design/screenshots/d83/background-home-dark.png` | 420948 | ARCHIVE_ONLY | Full visual archive; no application dependency or direct Markdown file link |
| `docs/design/screenshots/d83/background-home-light.png` | 352462 | ARCHIVE_ONLY | Full visual archive; no application dependency or direct Markdown file link |
| `docs/design/screenshots/d83/background-lesson-dark.png` | 187491 | ARCHIVE_ONLY | Full visual archive; no application dependency or direct Markdown file link |
| `docs/design/screenshots/d83/background-lesson-light.png` | 153838 | ARCHIVE_ONLY | Full visual archive; no application dependency or direct Markdown file link |
| `docs/design/screenshots/d83/background-login-dark.png` | 429969 | ARCHIVE_ONLY | Full visual archive; no application dependency or direct Markdown file link |
| `docs/design/screenshots/d83/background-login-light.png` | 363696 | ARCHIVE_ONLY | Full visual archive; no application dependency or direct Markdown file link |
| `docs/design/screenshots/d83/background-profile-dark.png` | 231599 | ARCHIVE_ONLY | Full visual archive; no application dependency or direct Markdown file link |
| `docs/design/screenshots/d83/background-profile-light.png` | 190280 | ARCHIVE_ONLY | Full visual archive; no application dependency or direct Markdown file link |
| `docs/design/screenshots/d83/background-publication-dark.png` | 289451 | ARCHIVE_ONLY | Full visual archive; no application dependency or direct Markdown file link |
| `docs/design/screenshots/d83/background-publication-light.png` | 225259 | ARCHIVE_ONLY | Full visual archive; no application dependency or direct Markdown file link |
| `docs/design/screenshots/d83/background-quiz-dark.png` | 188470 | ARCHIVE_ONLY | Full visual archive; no application dependency or direct Markdown file link |
| `docs/design/screenshots/d83/background-quiz-light.png` | 153808 | ARCHIVE_ONLY | Full visual archive; no application dependency or direct Markdown file link |
| `docs/design/screenshots/d83/background-register-dark.png` | 426756 | ARCHIVE_ONLY | Full visual archive; no application dependency or direct Markdown file link |
| `docs/design/screenshots/d83/background-register-light.png` | 361290 | ARCHIVE_ONLY | Full visual archive; no application dependency or direct Markdown file link |
| `docs/design/screenshots/d83/background-submissions-dark.png` | 279043 | ARCHIVE_ONLY | Full visual archive; no application dependency or direct Markdown file link |
| `docs/design/screenshots/d83/background-submissions-light.png` | 220733 | ARCHIVE_ONLY | Full visual archive; no application dependency or direct Markdown file link |
| `docs/design/screenshots/d83/baseline-assessment-dark.png` | 392118 | ARCHIVE_ONLY | Full visual archive; no application dependency or direct Markdown file link |
| `docs/design/screenshots/d83/baseline-assessment-light.png` | 341180 | ARCHIVE_ONLY | Full visual archive; no application dependency or direct Markdown file link |
| `docs/design/screenshots/d83/baseline-assignment-dark.png` | 266402 | ARCHIVE_ONLY | Full visual archive; no application dependency or direct Markdown file link |
| `docs/design/screenshots/d83/baseline-assignment-light.png` | 237467 | ARCHIVE_ONLY | Full visual archive; no application dependency or direct Markdown file link |
| `docs/design/screenshots/d83/baseline-course-dark.png` | 402245 | ARCHIVE_ONLY | Full visual archive; no application dependency or direct Markdown file link |
| `docs/design/screenshots/d83/baseline-course-light.png` | 336349 | ARCHIVE_ONLY | Full visual archive; no application dependency or direct Markdown file link |
| `docs/design/screenshots/d83/baseline-curriculum-dark.png` | 364393 | ARCHIVE_ONLY | Full visual archive; no application dependency or direct Markdown file link |
| `docs/design/screenshots/d83/baseline-curriculum-light.png` | 316590 | ARCHIVE_ONLY | Full visual archive; no application dependency or direct Markdown file link |
| `docs/design/screenshots/d83/baseline-dashboard-dark.png` | 391989 | ARCHIVE_ONLY | Full visual archive; no application dependency or direct Markdown file link |
| `docs/design/screenshots/d83/baseline-dashboard-light.png` | 334004 | ARCHIVE_ONLY | Full visual archive; no application dependency or direct Markdown file link |
| `docs/design/screenshots/d83/baseline-editor-dark.png` | 378818 | ARCHIVE_ONLY | Full visual archive; no application dependency or direct Markdown file link |
| `docs/design/screenshots/d83/baseline-editor-light.png` | 320059 | ARCHIVE_ONLY | Full visual archive; no application dependency or direct Markdown file link |
| `docs/design/screenshots/d83/baseline-home-dark.png` | 487936 | ARCHIVE_ONLY | Full visual archive; no application dependency or direct Markdown file link |
| `docs/design/screenshots/d83/baseline-home-light.png` | 422028 | ARCHIVE_ONLY | Full visual archive; no application dependency or direct Markdown file link |
| `docs/design/screenshots/d83/baseline-lesson-dark.png` | 270579 | ARCHIVE_ONLY | Full visual archive; no application dependency or direct Markdown file link |
| `docs/design/screenshots/d83/baseline-lesson-light.png` | 236729 | ARCHIVE_ONLY | Full visual archive; no application dependency or direct Markdown file link |
| `docs/design/screenshots/d83/baseline-login-dark.png` | 486766 | ARCHIVE_ONLY | Full visual archive; no application dependency or direct Markdown file link |
| `docs/design/screenshots/d83/baseline-login-light.png` | 425617 | ARCHIVE_ONLY | Full visual archive; no application dependency or direct Markdown file link |
| `docs/design/screenshots/d83/baseline-profile-dark.png` | 327546 | ARCHIVE_ONLY | Full visual archive; no application dependency or direct Markdown file link |
| `docs/design/screenshots/d83/baseline-profile-light.png` | 289073 | ARCHIVE_ONLY | Full visual archive; no application dependency or direct Markdown file link |
| `docs/design/screenshots/d83/baseline-publication-dark.png` | 428670 | ARCHIVE_ONLY | Full visual archive; no application dependency or direct Markdown file link |
| `docs/design/screenshots/d83/baseline-publication-light.png` | 369372 | ARCHIVE_ONLY | Full visual archive; no application dependency or direct Markdown file link |
| `docs/design/screenshots/d83/baseline-quiz-dark.png` | 245996 | ARCHIVE_ONLY | Full visual archive; no application dependency or direct Markdown file link |
| `docs/design/screenshots/d83/baseline-quiz-light.png` | 213572 | ARCHIVE_ONLY | Full visual archive; no application dependency or direct Markdown file link |
| `docs/design/screenshots/d83/baseline-register-dark.png` | 501959 | ARCHIVE_ONLY | Full visual archive; no application dependency or direct Markdown file link |
| `docs/design/screenshots/d83/baseline-register-light.png` | 440197 | ARCHIVE_ONLY | Full visual archive; no application dependency or direct Markdown file link |
| `docs/design/screenshots/d83/baseline-submissions-dark.png` | 387044 | ARCHIVE_ONLY | Full visual archive; no application dependency or direct Markdown file link |
| `docs/design/screenshots/d83/baseline-submissions-light.png` | 286866 | ARCHIVE_ONLY | Full visual archive; no application dependency or direct Markdown file link |
| `docs/design/screenshots/d83/before-focus.json` | 191 | GIT | Synthetic measured evidence / explicit report link |
| `docs/design/screenshots/d83/before-mobile-route-focus.png` | 164507 | ARCHIVE_ONLY | Full visual archive; no application dependency or direct Markdown file link |
| `docs/design/screenshots/d83/console-errors.json` | 2 | GIT | Synthetic measured evidence / explicit report link |
| `docs/design/screenshots/d83/contrast-dom.json` | 216009 | GIT | Synthetic measured evidence / explicit report link |
| `docs/design/screenshots/d83/contrast-measurements.json` | 286068 | GIT | Synthetic measured evidence / explicit report link |
| `docs/design/screenshots/d83/footer-light.png` | 427886 | ARCHIVE_ONLY | Full visual archive; no application dependency or direct Markdown file link |
| `docs/design/screenshots/d83/keyboard-assignment-390.png` | 87502 | ARCHIVE_ONLY | Full visual archive; no application dependency or direct Markdown file link |
| `docs/design/screenshots/d83/keyboard-console.json` | 514 | GIT | Synthetic measured evidence / explicit report link |
| `docs/design/screenshots/d83/keyboard-extra.json` | 1424 | GIT | Synthetic measured evidence / explicit report link |
| `docs/design/screenshots/d83/keyboard-results.json` | 826 | GIT | Synthetic measured evidence / explicit report link |
| `docs/design/screenshots/d83/layout-assessment-1280-zoom4-dark.png` | 54324 | ARCHIVE_ONLY | Full visual archive; no application dependency or direct Markdown file link |
| `docs/design/screenshots/d83/layout-assessment-320-zoom1-light.png` | 142796 | ARCHIVE_ONLY | Full visual archive; no application dependency or direct Markdown file link |
| `docs/design/screenshots/d83/layout-assignment-1280-zoom4-dark.png` | 37113 | ARCHIVE_ONLY | Full visual archive; no application dependency or direct Markdown file link |
| `docs/design/screenshots/d83/layout-assignment-320-zoom1-light.png` | 90805 | ARCHIVE_ONLY | Full visual archive; no application dependency or direct Markdown file link |
| `docs/design/screenshots/d83/layout-course-1280-zoom4-dark.png` | 48423 | ARCHIVE_ONLY | Full visual archive; no application dependency or direct Markdown file link |
| `docs/design/screenshots/d83/layout-course-320-zoom1-light.png` | 136379 | ARCHIVE_ONLY | Full visual archive; no application dependency or direct Markdown file link |
| `docs/design/screenshots/d83/layout-dashboard-1280-zoom4-dark.png` | 54422 | ARCHIVE_ONLY | Full visual archive; no application dependency or direct Markdown file link |
| `docs/design/screenshots/d83/layout-dashboard-320-zoom1-light.png` | 147587 | ARCHIVE_ONLY | Full visual archive; no application dependency or direct Markdown file link |
| `docs/design/screenshots/d83/layout-editor-1280-zoom4-dark.png` | 54631 | ARCHIVE_ONLY | Full visual archive; no application dependency or direct Markdown file link |
| `docs/design/screenshots/d83/layout-editor-320-zoom1-light.png` | 141723 | ARCHIVE_ONLY | Full visual archive; no application dependency or direct Markdown file link |
| `docs/design/screenshots/d83/layout-home-1280-zoom4-dark.png` | 50267 | ARCHIVE_ONLY | Full visual archive; no application dependency or direct Markdown file link |
| `docs/design/screenshots/d83/layout-home-320-zoom1-light.png` | 167423 | ARCHIVE_ONLY | Full visual archive; no application dependency or direct Markdown file link |
| `docs/design/screenshots/d83/layout-lesson-1280-zoom4-dark.png` | 37069 | ARCHIVE_ONLY | Full visual archive; no application dependency or direct Markdown file link |
| `docs/design/screenshots/d83/layout-lesson-320-zoom1-light.png` | 93736 | ARCHIVE_ONLY | Full visual archive; no application dependency or direct Markdown file link |
| `docs/design/screenshots/d83/layout-login-1280-zoom4-dark.png` | 48289 | ARCHIVE_ONLY | Full visual archive; no application dependency or direct Markdown file link |
| `docs/design/screenshots/d83/layout-login-320-zoom1-light.png` | 155391 | ARCHIVE_ONLY | Full visual archive; no application dependency or direct Markdown file link |
| `docs/design/screenshots/d83/layout-matrix.json` | 63050 | GIT | Synthetic measured evidence / explicit report link |
| `docs/design/screenshots/d83/layout-profile-1280-zoom4-dark.png` | 47891 | ARCHIVE_ONLY | Full visual archive; no application dependency or direct Markdown file link |
| `docs/design/screenshots/d83/layout-profile-320-zoom1-light.png` | 134506 | ARCHIVE_ONLY | Full visual archive; no application dependency or direct Markdown file link |
| `docs/design/screenshots/d83/layout-publication-1280-zoom4-dark.png` | 54802 | ARCHIVE_ONLY | Full visual archive; no application dependency or direct Markdown file link |
| `docs/design/screenshots/d83/layout-publication-320-zoom1-light.png` | 141328 | ARCHIVE_ONLY | Full visual archive; no application dependency or direct Markdown file link |
| `docs/design/screenshots/d83/layout-quiz-1280-zoom4-dark.png` | 36921 | ARCHIVE_ONLY | Full visual archive; no application dependency or direct Markdown file link |
| `docs/design/screenshots/d83/layout-quiz-320-zoom1-light.png` | 82450 | ARCHIVE_ONLY | Full visual archive; no application dependency or direct Markdown file link |
| `docs/design/screenshots/d83/layout-register-1280-zoom4-dark.png` | 49196 | ARCHIVE_ONLY | Full visual archive; no application dependency or direct Markdown file link |
| `docs/design/screenshots/d83/layout-register-320-zoom1-light.png` | 159137 | ARCHIVE_ONLY | Full visual archive; no application dependency or direct Markdown file link |
| `docs/design/screenshots/d83/media-captions-1280.png` | 216765 | ARCHIVE_ONLY | Full visual archive; no application dependency or direct Markdown file link |
| `docs/design/screenshots/d83/media-footer-results.json` | 1418 | GIT | Synthetic measured evidence / explicit report link |
| `docs/design/screenshots/d83/native-probe-1.png` | 428636 | ARCHIVE_ONLY | Full visual archive; no application dependency or direct Markdown file link |
| `docs/design/screenshots/d83/native-probe-2.png` | 131645 | ARCHIVE_ONLY | Full visual archive; no application dependency or direct Markdown file link |
| `docs/design/screenshots/d83/native-probe-4.png` | 50510 | ARCHIVE_ONLY | Full visual archive; no application dependency or direct Markdown file link |
| `docs/design/screenshots/d83/reduced-ai-320.png` | 101096 | ARCHIVE_ONLY | Full visual archive; no application dependency or direct Markdown file link |
| `docs/design/screenshots/d83/reduced-results.json` | 183 | GIT | Synthetic measured evidence / explicit report link |
| `docs/design/screenshots/d83/stage-background-0.png` | 423279 | ARCHIVE_ONLY | Full visual archive; no application dependency or direct Markdown file link |
| `docs/design/screenshots/d83/stage-background-1.png` | 422019 | ARCHIVE_ONLY | Full visual archive; no application dependency or direct Markdown file link |
| `docs/design/screenshots/d83/stage-background-2.png` | 422670 | ARCHIVE_ONLY | Full visual archive; no application dependency or direct Markdown file link |
| `docs/design/screenshots/d83/stage-background-3.png` | 421788 | ARCHIVE_ONLY | Full visual archive; no application dependency or direct Markdown file link |
| `docs/design/screenshots/d83/stage-background-4.png` | 423109 | ARCHIVE_ONLY | Full visual archive; no application dependency or direct Markdown file link |
| `docs/design/screenshots/d83/stage-contrast-results.json` | 1476 | GIT | Synthetic measured evidence / explicit report link |
| `docs/design/screenshots/d83/stage-repeat.json` | 367 | GIT | Synthetic measured evidence / explicit report link |
| `docs/design/screenshots/d83/zoom-probe.json` | 818 | GIT | Synthetic measured evidence / explicit report link |
| `docs/design/screenshots/d84/ascii-final-renderer.json` | 3141 | GIT | Synthetic measured evidence / explicit report link |
| `docs/design/screenshots/d84/audio-results.json` | 115 | GIT | Synthetic measured evidence / explicit report link |
| `docs/design/screenshots/d84/baseline-frames.json` | 208 | GIT | Synthetic measured evidence / explicit report link |
| `docs/design/screenshots/d84/baseline-home-1440-light.png` | 424076 | ARCHIVE_ONLY | Full visual archive; no application dependency or direct Markdown file link |
| `docs/design/screenshots/d84/baseline-home-390-dark.png` | 197523 | ARCHIVE_ONLY | Full visual archive; no application dependency or direct Markdown file link |
| `docs/design/screenshots/d84/baseline-loads.json` | 225162 | GIT | Synthetic measured evidence / explicit report link |
| `docs/design/screenshots/d84/baseline-modules.json` | 84264 | GIT | Synthetic measured evidence / explicit report link |
| `docs/design/screenshots/d84/bundle-sizes.json` | 8277 | GIT | Synthetic measured evidence / explicit report link |
| `docs/design/screenshots/d84/catalog-experiment-loads.json` | 245354 | GIT | Synthetic measured evidence / explicit report link |
| `docs/design/screenshots/d84/final-assessment-390-kk-dark.png` | 168988 | ARCHIVE_ONLY | Full visual archive; no application dependency or direct Markdown file link |
| `docs/design/screenshots/d84/final-course-390-kk-dark.png` | 178701 | ARCHIVE_ONLY | Full visual archive; no application dependency or direct Markdown file link |
| `docs/design/screenshots/d84/final-curriculum-390-kk-dark.png` | 168723 | ARCHIVE_ONLY | Full visual archive; no application dependency or direct Markdown file link |
| `docs/design/screenshots/d84/final-dashboard-390-kk-dark.png` | 174084 | ARCHIVE_ONLY | Full visual archive; no application dependency or direct Markdown file link |
| `docs/design/screenshots/d84/final-editor-390-kk-dark.png` | 170199 | ARCHIVE_ONLY | Full visual archive; no application dependency or direct Markdown file link |
| `docs/design/screenshots/d84/final-home-1440-light.png` | 426261 | ARCHIVE_ONLY | Full visual archive; no application dependency or direct Markdown file link |
| `docs/design/screenshots/d84/final-home-390-dark.png` | 198797 | ARCHIVE_ONLY | Full visual archive; no application dependency or direct Markdown file link |
| `docs/design/screenshots/d84/final-home-390-kk-dark.png` | 185622 | ARCHIVE_ONLY | Full visual archive; no application dependency or direct Markdown file link |
| `docs/design/screenshots/d84/final-lesson-390-kk-dark.png` | 101038 | ARCHIVE_ONLY | Full visual archive; no application dependency or direct Markdown file link |
| `docs/design/screenshots/d84/final-login-390-kk-dark.png` | 175766 | ARCHIVE_ONLY | Full visual archive; no application dependency or direct Markdown file link |
| `docs/design/screenshots/d84/final-profile-390-kk-dark.png` | 159672 | ARCHIVE_ONLY | Full visual archive; no application dependency or direct Markdown file link |
| `docs/design/screenshots/d84/final-register-390-kk-dark.png` | 180061 | ARCHIVE_ONLY | Full visual archive; no application dependency or direct Markdown file link |
| `docs/design/screenshots/d84/lazy-error.png` | 214204 | ARCHIVE_ONLY | Full visual archive; no application dependency or direct Markdown file link |
| `docs/design/screenshots/d84/lazy-loading.png` | 182392 | ARCHIVE_ONLY | Full visual archive; no application dependency or direct Markdown file link |
| `docs/design/screenshots/d84/paired-frames.json` | 1331 | GIT | Synthetic measured evidence / explicit report link |
| `docs/design/screenshots/d84/paired-loads.json` | 44401 | GIT | Synthetic measured evidence / explicit report link |
| `docs/design/screenshots/d84/reduced-home-320.png` | 162913 | ARCHIVE_ONLY | Full visual archive; no application dependency or direct Markdown file link |
| `docs/design/screenshots/d84/reduced-results.json` | 152 | GIT | Synthetic measured evidence / explicit report link |
| `docs/design/screenshots/d84/verification-layouts.json` | 12110 | GIT | Synthetic measured evidence / explicit report link |
| `docs/design/screenshots/d84/verification-results.json` | 1890 | GIT | Synthetic measured evidence / explicit report link |
| `docs/design/screenshots/d84/visibility-results.json` | 394 | GIT | Synthetic measured evidence / explicit report link |
| `docs/instructor-studio/evidence/d71/after-1440-light.png` | 154088 | GIT | Synthetic measured evidence / explicit report link |
| `docs/instructor-studio/evidence/d71/after-390-dark.png` | 67707 | GIT | Synthetic measured evidence / explicit report link |
| `docs/instructor-studio/evidence/d71/before-1440-light.png` | 160151 | GIT | Synthetic measured evidence / explicit report link |
| `docs/instructor-studio/evidence/d71/before-390-dark.png` | 62777 | GIT | Synthetic measured evidence / explicit report link |
| `docs/instructor-studio/evidence/d71/browser-results.json` | 27581 | GIT | Synthetic measured evidence / explicit report link |
| `docs/instructor-studio/evidence/d71/reduced.json` | 81 | GIT | Synthetic measured evidence / explicit report link |
| `docs/instructor-studio/evidence/d71-hotfix/after-1440-ru-dark.png` | 424653 | ARCHIVE_ONLY | Full visual archive; no application dependency or direct Markdown file link |
| `docs/instructor-studio/evidence/d71-hotfix/after-1440-ru-light.png` | 358821 | ARCHIVE_ONLY | Full visual archive; no application dependency or direct Markdown file link |
| `docs/instructor-studio/evidence/d71-hotfix/after-320-ru-dark.png` | 179586 | ARCHIVE_ONLY | Full visual archive; no application dependency or direct Markdown file link |
| `docs/instructor-studio/evidence/d71-hotfix/after-320-ru-light.png` | 167135 | ARCHIVE_ONLY | Full visual archive; no application dependency or direct Markdown file link |
| `docs/instructor-studio/evidence/d71-hotfix/after-390-ru-dark.png` | 200910 | ARCHIVE_ONLY | Full visual archive; no application dependency or direct Markdown file link |
| `docs/instructor-studio/evidence/d71-hotfix/after-390-ru-light.png` | 177030 | ARCHIVE_ONLY | Full visual archive; no application dependency or direct Markdown file link |
| `docs/instructor-studio/evidence/d71-hotfix/before-1440-ru-dark.png` | 408965 | ARCHIVE_ONLY | Full visual archive; no application dependency or direct Markdown file link |
| `docs/instructor-studio/evidence/d71-hotfix/before-runtime.json` | 2811 | GIT | Synthetic measured evidence / explicit report link |
| `docs/instructor-studio/evidence/d71-hotfix/preservation.json` | 557 | GIT | Synthetic measured evidence / explicit report link |
| `docs/instructor-studio/evidence/d71-hotfix/runtime-results.json` | 35462 | GIT | Synthetic measured evidence / explicit report link |
| `docs/instructor-studio/evidence/d71-hotfix/verification.json` | 1734 | GIT | Synthetic measured evidence / explicit report link |
| `docs/instructor-studio/evidence/d72a/browser-results.json` | 3648 | GIT | Synthetic measured evidence / explicit report link |
| `docs/instructor-studio/evidence/d72a/dirty-editor.png` | 166576 | GIT | Synthetic measured evidence / explicit report link |
| `docs/instructor-studio/evidence/d72a/reproduction.json` | 111 | GIT | Synthetic measured evidence / explicit report link |
| `docs/instructor-studio/evidence/d72b/additional-results.json` | 605 | GIT | Synthetic measured evidence / explicit report link |
| `docs/instructor-studio/evidence/d72b/after-curriculum-1440.png` | 333610 | ARCHIVE_ONLY | Full visual archive; no application dependency or direct Markdown file link |
| `docs/instructor-studio/evidence/d72b/after-curriculum-390.png` | 187870 | ARCHIVE_ONLY | Full visual archive; no application dependency or direct Markdown file link |
| `docs/instructor-studio/evidence/d72b/after-edit-1440.png` | 324155 | ARCHIVE_ONLY | Full visual archive; no application dependency or direct Markdown file link |
| `docs/instructor-studio/evidence/d72b/after-edit-390.png` | 188085 | ARCHIVE_ONLY | Full visual archive; no application dependency or direct Markdown file link |
| `docs/instructor-studio/evidence/d72b/after-lesson-1440.png` | 254428 | ARCHIVE_ONLY | Full visual archive; no application dependency or direct Markdown file link |
| `docs/instructor-studio/evidence/d72b/after-lesson-390.png` | 128111 | ARCHIVE_ONLY | Full visual archive; no application dependency or direct Markdown file link |
| `docs/instructor-studio/evidence/d72b/comparison-without-new-css-curriculum-1440.png` | 348339 | ARCHIVE_ONLY | Full visual archive; no application dependency or direct Markdown file link |
| `docs/instructor-studio/evidence/d72b/comparison-without-new-css-curriculum-390.png` | 189012 | ARCHIVE_ONLY | Full visual archive; no application dependency or direct Markdown file link |
| `docs/instructor-studio/evidence/d72b/comparison-without-new-css-edit-1440.png` | 329079 | ARCHIVE_ONLY | Full visual archive; no application dependency or direct Markdown file link |
| `docs/instructor-studio/evidence/d72b/comparison-without-new-css-edit-390.png` | 181272 | ARCHIVE_ONLY | Full visual archive; no application dependency or direct Markdown file link |
| `docs/instructor-studio/evidence/d72b/final-states-results.json` | 387 | GIT | Synthetic measured evidence / explicit report link |
| `docs/instructor-studio/evidence/d72b/initial-interaction-attempt.json` | 487 | GIT | Synthetic measured evidence / explicit report link |
| `docs/instructor-studio/evidence/d72b/layout-results.json` | 29906 | GIT | Synthetic measured evidence / explicit report link |
| `docs/instructor-studio/evidence/d72b/preservation.json` | 484 | GIT | Synthetic measured evidence / explicit report link |
| `docs/instructor-studio/evidence/d72b/reduced-320-kk-200.png` | 143837 | ARCHIVE_ONLY | Full visual archive; no application dependency or direct Markdown file link |
| `docs/instructor-studio/evidence/d72b/reduced-results.json` | 77 | GIT | Synthetic measured evidence / explicit report link |
| `docs/instructor-studio/evidence/d72b/reorder-error-320-200.png` | 140138 | ARCHIVE_ONLY | Full visual archive; no application dependency or direct Markdown file link |
| `docs/instructor-studio/evidence/d72b/retry-results.json` | 189 | GIT | Synthetic measured evidence / explicit report link |
| `docs/instructor-studio/evidence/d72b/verification-summary.json` | 1613 | GIT | Synthetic measured evidence / explicit report link |
| `docs/instructor-studio/evidence/d73/assessment-1440-dark-normal.png` | 328168 | GIT | Synthetic measured evidence / explicit report link |
| `docs/instructor-studio/evidence/d73/assessment-1440-light-normal.png` | 273051 | ARCHIVE_ONLY | Full visual archive; no application dependency or direct Markdown file link |
| `docs/instructor-studio/evidence/d73/assessment-320-dark-normal.png` | 131591 | ARCHIVE_ONLY | Full visual archive; no application dependency or direct Markdown file link |
| `docs/instructor-studio/evidence/d73/assessment-320-dark-text200.png` | 139957 | ARCHIVE_ONLY | Full visual archive; no application dependency or direct Markdown file link |
| `docs/instructor-studio/evidence/d73/assessment-320-light-normal.png` | 117005 | ARCHIVE_ONLY | Full visual archive; no application dependency or direct Markdown file link |
| `docs/instructor-studio/evidence/d73/assessment-390-dark-normal.png` | 140788 | ARCHIVE_ONLY | Full visual archive; no application dependency or direct Markdown file link |
| `docs/instructor-studio/evidence/d73/assessment-390-light-normal.png` | 131723 | ARCHIVE_ONLY | Full visual archive; no application dependency or direct Markdown file link |
| `docs/instructor-studio/evidence/d73/flows-continuation.json` | 872 | GIT | Synthetic measured evidence / explicit report link |
| `docs/instructor-studio/evidence/d73/flows-first-attempt.json` | 1781 | GIT | Synthetic measured evidence / explicit report link |
| `docs/instructor-studio/evidence/d73/flows-results.json` | 2394 | GIT | Synthetic measured evidence / explicit report link |
| `docs/instructor-studio/evidence/d73/keyboard-session-results.json` | 462 | GIT | Synthetic measured evidence / explicit report link |
| `docs/instructor-studio/evidence/d73/layout-results.json` | 27098 | GIT | Synthetic measured evidence / explicit report link |
| `docs/instructor-studio/evidence/d73/preservation.json` | 1171 | GIT | Synthetic measured evidence / explicit report link |
| `docs/instructor-studio/evidence/d73/recovered-pre-fix.json` | 461 | GIT | Synthetic measured evidence / explicit report link |
| `docs/instructor-studio/evidence/d73/reduced-results.json` | 94 | GIT | Synthetic measured evidence / explicit report link |
| `docs/instructor-studio/evidence/d73/review-refresh-error.json` | 41 | GIT | Synthetic measured evidence / explicit report link |
| `docs/instructor-studio/evidence/d73/rubric-reduced-320-kk-dark-text200.png` | 125818 | GIT | Synthetic measured evidence / explicit report link |
| `docs/instructor-studio/evidence/d73/submissions-1440-dark-normal.png` | 413024 | ARCHIVE_ONLY | Full visual archive; no application dependency or direct Markdown file link |
| `docs/instructor-studio/evidence/d73/submissions-1440-light-normal.png` | 353602 | ARCHIVE_ONLY | Full visual archive; no application dependency or direct Markdown file link |
| `docs/instructor-studio/evidence/d73/submissions-320-dark-normal.png` | 149056 | ARCHIVE_ONLY | Full visual archive; no application dependency or direct Markdown file link |
| `docs/instructor-studio/evidence/d73/submissions-320-dark-text200.png` | 152010 | GIT | Synthetic measured evidence / explicit report link |
| `docs/instructor-studio/evidence/d73/submissions-320-light-normal.png` | 131777 | ARCHIVE_ONLY | Full visual archive; no application dependency or direct Markdown file link |
| `docs/instructor-studio/evidence/d73/submissions-390-dark-normal.png` | 165308 | ARCHIVE_ONLY | Full visual archive; no application dependency or direct Markdown file link |
| `docs/instructor-studio/evidence/d73/submissions-390-light-normal.png` | 150189 | GIT | Synthetic measured evidence / explicit report link |
| `docs/instructor-studio/evidence/d73/verification.json` | 2978 | GIT | Synthetic measured evidence / explicit report link |
| `docs/instructor-studio/evidence/d74/attempts.json` | 723 | GIT | Synthetic measured evidence / explicit report link |
| `docs/instructor-studio/evidence/d74/author-blocked-1440.png` | 339406 | GIT | Synthetic measured evidence / explicit report link |
| `docs/instructor-studio/evidence/d74/author-stale.png` | 389831 | GIT | Synthetic measured evidence / explicit report link |
| `docs/instructor-studio/evidence/d74/failure.txt` | 59 | GIT | Synthetic measured evidence / explicit report link |
| `docs/instructor-studio/evidence/d74/keyboard.json` | 64 | GIT | Synthetic measured evidence / explicit report link |
| `docs/instructor-studio/evidence/d74/layout-results.json` | 26882 | GIT | Synthetic measured evidence / explicit report link |
| `docs/instructor-studio/evidence/d74/navigation-results.json` | 615 | GIT | Synthetic measured evidence / explicit report link |
| `docs/instructor-studio/evidence/d74/pending-review-results.json` | 180 | GIT | Synthetic measured evidence / explicit report link |
| `docs/instructor-studio/evidence/d74/preservation.json` | 1243 | GIT | Synthetic measured evidence / explicit report link |
| `docs/instructor-studio/evidence/d74/publication-1440-dark-normal.png` | 423305 | GIT | Synthetic measured evidence / explicit report link |
| `docs/instructor-studio/evidence/d74/publication-1440-light-normal.png` | 365081 | ARCHIVE_ONLY | Full visual archive; no application dependency or direct Markdown file link |
| `docs/instructor-studio/evidence/d74/publication-320-dark-normal.png` | 167014 | ARCHIVE_ONLY | Full visual archive; no application dependency or direct Markdown file link |
| `docs/instructor-studio/evidence/d74/publication-320-dark-text200.png` | 155516 | ARCHIVE_ONLY | Full visual archive; no application dependency or direct Markdown file link |
| `docs/instructor-studio/evidence/d74/publication-320-light-normal.png` | 152423 | ARCHIVE_ONLY | Full visual archive; no application dependency or direct Markdown file link |
| `docs/instructor-studio/evidence/d74/publication-390-dark-normal.png` | 193480 | ARCHIVE_ONLY | Full visual archive; no application dependency or direct Markdown file link |
| `docs/instructor-studio/evidence/d74/publication-390-light-normal.png` | 173099 | ARCHIVE_ONLY | Full visual archive; no application dependency or direct Markdown file link |
| `docs/instructor-studio/evidence/d74/publication-results.json` | 1476 | GIT | Synthetic measured evidence / explicit report link |
| `docs/instructor-studio/evidence/d74/published-admin-1440.png` | 340794 | ARCHIVE_ONLY | Full visual archive; no application dependency or direct Markdown file link |
| `docs/instructor-studio/evidence/d74/reduced-results.json` | 94 | GIT | Synthetic measured evidence / explicit report link |
| `docs/instructor-studio/evidence/d74/review-reduced-320-kk-dark-text200.png` | 133244 | GIT | Synthetic measured evidence / explicit report link |
| `docs/instructor-studio/evidence/d74/reviews-1440-dark-normal.png` | 464138 | ARCHIVE_ONLY | Full visual archive; no application dependency or direct Markdown file link |
| `docs/instructor-studio/evidence/d74/reviews-1440-light-normal.png` | 410875 | ARCHIVE_ONLY | Full visual archive; no application dependency or direct Markdown file link |
| `docs/instructor-studio/evidence/d74/reviews-320-dark-normal.png` | 180445 | ARCHIVE_ONLY | Full visual archive; no application dependency or direct Markdown file link |
| `docs/instructor-studio/evidence/d74/reviews-320-dark-text200.png` | 180713 | GIT | Synthetic measured evidence / explicit report link |
| `docs/instructor-studio/evidence/d74/reviews-320-light-normal.png` | 164928 | ARCHIVE_ONLY | Full visual archive; no application dependency or direct Markdown file link |
| `docs/instructor-studio/evidence/d74/reviews-390-dark-normal.png` | 210968 | ARCHIVE_ONLY | Full visual archive; no application dependency or direct Markdown file link |
| `docs/instructor-studio/evidence/d74/reviews-390-light-normal.png` | 190760 | ARCHIVE_ONLY | Full visual archive; no application dependency or direct Markdown file link |
| `docs/instructor-studio/evidence/d74/verification.json` | 3678 | GIT | Synthetic measured evidence / explicit report link |
| `docs/instructor-studio/evidence/d75/admin-dashboard-1440-dark-normal.png` | 424584 | ARCHIVE_ONLY | Full visual archive; no application dependency or direct Markdown file link |
| `docs/instructor-studio/evidence/d75/admin-dashboard-320-dark-text200.png` | 169829 | ARCHIVE_ONLY | Full visual archive; no application dependency or direct Markdown file link |
| `docs/instructor-studio/evidence/d75/admin-dashboard-390-light-normal.png` | 174909 | ARCHIVE_ONLY | Full visual archive; no application dependency or direct Markdown file link |
| `docs/instructor-studio/evidence/d75/admin-review-1440-dark-normal.png` | 436709 | ARCHIVE_ONLY | Full visual archive; no application dependency or direct Markdown file link |
| `docs/instructor-studio/evidence/d75/admin-review-320-dark-text200.png` | 187706 | ARCHIVE_ONLY | Full visual archive; no application dependency or direct Markdown file link |
| `docs/instructor-studio/evidence/d75/admin-review-390-light-normal.png` | 182033 | ARCHIVE_ONLY | Full visual archive; no application dependency or direct Markdown file link |
| `docs/instructor-studio/evidence/d75/assessment-1440.png` | 335164 | ARCHIVE_ONLY | Full visual archive; no application dependency or direct Markdown file link |
| `docs/instructor-studio/evidence/d75/assessment-results.json` | 1385 | GIT | Synthetic measured evidence / explicit report link |
| `docs/instructor-studio/evidence/d75/assignment-1440-dark-normal.png` | 437232 | ARCHIVE_ONLY | Full visual archive; no application dependency or direct Markdown file link |
| `docs/instructor-studio/evidence/d75/assignment-320-dark-text200.png` | 149443 | GIT | Synthetic measured evidence / explicit report link |
| `docs/instructor-studio/evidence/d75/assignment-390-light-normal.png` | 180051 | ARCHIVE_ONLY | Full visual archive; no application dependency or direct Markdown file link |
| `docs/instructor-studio/evidence/d75/attachments-1440-dark-normal.png` | 384988 | ARCHIVE_ONLY | Full visual archive; no application dependency or direct Markdown file link |
| `docs/instructor-studio/evidence/d75/attachments-320-dark-text200.png` | 156941 | ARCHIVE_ONLY | Full visual archive; no application dependency or direct Markdown file link |
| `docs/instructor-studio/evidence/d75/attachments-390-light-normal.png` | 157909 | ARCHIVE_ONLY | Full visual archive; no application dependency or direct Markdown file link |
| `docs/instructor-studio/evidence/d75/audio-bounded.json` | 141 | GIT | Synthetic measured evidence / explicit report link |
| `docs/instructor-studio/evidence/d75/audio-final.json` | 507 | GIT | Synthetic measured evidence / explicit report link |
| `docs/instructor-studio/evidence/d75/audio-state.json` | 32 | GIT | Synthetic measured evidence / explicit report link |
| `docs/instructor-studio/evidence/d75/author-continuation-results.json` | 350 | GIT | Synthetic measured evidence / explicit report link |
| `docs/instructor-studio/evidence/d75/author-failure.txt` | 68 | GIT | Synthetic measured evidence / explicit report link |
| `docs/instructor-studio/evidence/d75/author-results.json` | 1033 | GIT | Synthetic measured evidence / explicit report link |
| `docs/instructor-studio/evidence/d75/author-stale.png` | 389896 | ARCHIVE_ONLY | Full visual archive; no application dependency or direct Markdown file link |
| `docs/instructor-studio/evidence/d75/before-results.json` | 507 | GIT | Synthetic measured evidence / explicit report link |
| `docs/instructor-studio/evidence/d75/collection-1440-dark-normal.png` | 368699 | ARCHIVE_ONLY | Full visual archive; no application dependency or direct Markdown file link |
| `docs/instructor-studio/evidence/d75/collection-320-dark-text200.png` | 180814 | ARCHIVE_ONLY | Full visual archive; no application dependency or direct Markdown file link |
| `docs/instructor-studio/evidence/d75/collection-390-light-normal.png` | 164960 | ARCHIVE_ONLY | Full visual archive; no application dependency or direct Markdown file link |
| `docs/instructor-studio/evidence/d75/curriculum-1440-dark-normal.png` | 427077 | ARCHIVE_ONLY | Full visual archive; no application dependency or direct Markdown file link |
| `docs/instructor-studio/evidence/d75/curriculum-320-dark-text200.png` | 162949 | ARCHIVE_ONLY | Full visual archive; no application dependency or direct Markdown file link |
| `docs/instructor-studio/evidence/d75/curriculum-390-light-normal.png` | 179562 | ARCHIVE_ONLY | Full visual archive; no application dependency or direct Markdown file link |
| `docs/instructor-studio/evidence/d75/curriculum-media-1440.png` | 310641 | GIT | Synthetic measured evidence / explicit report link |
| `docs/instructor-studio/evidence/d75/dashboard-1440-dark-normal.png` | 424700 | ARCHIVE_ONLY | Full visual archive; no application dependency or direct Markdown file link |
| `docs/instructor-studio/evidence/d75/dashboard-320-dark-text200.png` | 168487 | ARCHIVE_ONLY | Full visual archive; no application dependency or direct Markdown file link |
| `docs/instructor-studio/evidence/d75/dashboard-390-light-normal.png` | 174888 | GIT | Synthetic measured evidence / explicit report link |
| `docs/instructor-studio/evidence/d75/dashboard-performance.json` | 623 | GIT | Synthetic measured evidence / explicit report link |
| `docs/instructor-studio/evidence/d75/dashboard-results.json` | 194 | GIT | Synthetic measured evidence / explicit report link |
| `docs/instructor-studio/evidence/d75/evidence-inventory.json` | 13950 | GIT | Synthetic measured evidence / explicit report link |
| `docs/instructor-studio/evidence/d75/font-recheck.json` | 167 | GIT | Synthetic measured evidence / explicit report link |
| `docs/instructor-studio/evidence/d75/footer.json` | 929 | GIT | Synthetic measured evidence / explicit report link |
| `docs/instructor-studio/evidence/d75/keyboard.json` | 67 | GIT | Synthetic measured evidence / explicit report link |
| `docs/instructor-studio/evidence/d75/layout-results.json` | 196490 | GIT | Synthetic measured evidence / explicit report link |
| `docs/instructor-studio/evidence/d75/lesson-1440-dark-normal.png` | 423996 | ARCHIVE_ONLY | Full visual archive; no application dependency or direct Markdown file link |
| `docs/instructor-studio/evidence/d75/lesson-320-dark-text200.png` | 172839 | ARCHIVE_ONLY | Full visual archive; no application dependency or direct Markdown file link |
| `docs/instructor-studio/evidence/d75/lesson-390-light-normal.png` | 180589 | ARCHIVE_ONLY | Full visual archive; no application dependency or direct Markdown file link |
| `docs/instructor-studio/evidence/d75/media-diagnostics.json` | 484 | GIT | Synthetic measured evidence / explicit report link |
| `docs/instructor-studio/evidence/d75/media-reopen-results.json` | 379 | GIT | Synthetic measured evidence / explicit report link |
| `docs/instructor-studio/evidence/d75/metadata-1440-dark-normal.png` | 418502 | ARCHIVE_ONLY | Full visual archive; no application dependency or direct Markdown file link |
| `docs/instructor-studio/evidence/d75/metadata-320-dark-text200.png` | 164104 | GIT | Synthetic measured evidence / explicit report link |
| `docs/instructor-studio/evidence/d75/metadata-390-light-normal.png` | 180403 | ARCHIVE_ONLY | Full visual archive; no application dependency or direct Markdown file link |
| `docs/instructor-studio/evidence/d75/metadata-native-zoom-attempt.png` | 408320 | ARCHIVE_ONLY | Full visual archive; no application dependency or direct Markdown file link |
| `docs/instructor-studio/evidence/d75/metadata-reduced-320-kk-dark-text200.png` | 129987 | ARCHIVE_ONLY | Full visual archive; no application dependency or direct Markdown file link |
| `docs/instructor-studio/evidence/d75/native-zoom.json` | 183 | GIT | Synthetic measured evidence / explicit report link |
| `docs/instructor-studio/evidence/d75/network-paths.json` | 8455 | GIT | Synthetic measured evidence / explicit report link |
| `docs/instructor-studio/evidence/d75/publication-1440-dark-normal.png` | 451157 | ARCHIVE_ONLY | Full visual archive; no application dependency or direct Markdown file link |
| `docs/instructor-studio/evidence/d75/publication-320-dark-text200.png` | 163802 | ARCHIVE_ONLY | Full visual archive; no application dependency or direct Markdown file link |
| `docs/instructor-studio/evidence/d75/publication-390-light-normal.png` | 182979 | ARCHIVE_ONLY | Full visual archive; no application dependency or direct Markdown file link |
| `docs/instructor-studio/evidence/d75/publication-results.json` | 1259 | GIT | Synthetic measured evidence / explicit report link |
| `docs/instructor-studio/evidence/d75/published-admin-1440.png` | 346686 | ARCHIVE_ONLY | Full visual archive; no application dependency or direct Markdown file link |
| `docs/instructor-studio/evidence/d75/quiz-1440-dark-normal.png` | 455083 | ARCHIVE_ONLY | Full visual archive; no application dependency or direct Markdown file link |
| `docs/instructor-studio/evidence/d75/quiz-320-dark-text200.png` | 162939 | ARCHIVE_ONLY | Full visual archive; no application dependency or direct Markdown file link |
| `docs/instructor-studio/evidence/d75/quiz-390-light-normal.png` | 176365 | ARCHIVE_ONLY | Full visual archive; no application dependency or direct Markdown file link |
| `docs/instructor-studio/evidence/d75/reduced-results.json` | 113 | GIT | Synthetic measured evidence / explicit report link |
| `docs/instructor-studio/evidence/d75/review-continuation-results.json` | 839 | GIT | Synthetic measured evidence / explicit report link |
| `docs/instructor-studio/evidence/d75/runtime-errors.json` | 234 | GIT | Synthetic measured evidence / explicit report link |
| `docs/instructor-studio/evidence/d75/security-extra.json` | 391 | GIT | Synthetic measured evidence / explicit report link |
| `docs/instructor-studio/evidence/d75/session-switch-results.json` | 358 | GIT | Synthetic measured evidence / explicit report link |
| `docs/instructor-studio/evidence/d75/shared-footer-390-ru-text200.png` | 177143 | GIT | Synthetic measured evidence / explicit report link |
| `docs/instructor-studio/evidence/d75/student-history-detail-1440.png` | 286538 | GIT | Synthetic measured evidence / explicit report link |
| `docs/instructor-studio/evidence/d75/student-review-failure.txt` | 242 | GIT | Synthetic measured evidence / explicit report link |
| `docs/instructor-studio/evidence/d75/student-review-results.json` | 921 | GIT | Synthetic measured evidence / explicit report link |
| `docs/instructor-studio/evidence/d75/student-reviewed-history.png` | 220058 | ARCHIVE_ONLY | Full visual archive; no application dependency or direct Markdown file link |
| `docs/instructor-studio/evidence/d75/student-submission-pending.png` | 222490 | ARCHIVE_ONLY | Full visual archive; no application dependency or direct Markdown file link |
| `docs/instructor-studio/evidence/d75/submissions-1440-dark-normal.png` | 476830 | ARCHIVE_ONLY | Full visual archive; no application dependency or direct Markdown file link |
| `docs/instructor-studio/evidence/d75/submissions-320-dark-text200.png` | 167024 | ARCHIVE_ONLY | Full visual archive; no application dependency or direct Markdown file link |
| `docs/instructor-studio/evidence/d75/submissions-390-light-normal.png` | 198517 | ARCHIVE_ONLY | Full visual archive; no application dependency or direct Markdown file link |
| `docs/instructor-studio/evidence/d75/video-play-result.json` | 133 | GIT | Synthetic measured evidence / explicit report link |
| `docs/instructor-studio/evidence/d75/video-state.json` | 81 | GIT | Synthetic measured evidence / explicit report link |
| `docs/design/screenshots/d85/assessment-1440-light.png` | 323502 | GIT | Synthetic measured evidence / explicit report link |
| `docs/design/screenshots/d85/assessment-1440.png` | 331950 | GIT | Synthetic measured evidence / explicit report link |
| `docs/design/screenshots/d85/assessment-320-dark-text200.png` | 147671 | GIT | Synthetic measured evidence / explicit report link |
| `docs/design/screenshots/d85/assessment-results.json` | 1385 | GIT | Synthetic measured evidence / explicit report link |
| `docs/design/screenshots/d85/author-results.json` | 783 | GIT | Synthetic measured evidence / explicit report link |
| `docs/design/screenshots/d85/author-stale.png` | 387770 | GIT | Synthetic measured evidence / explicit report link |
| `docs/design/screenshots/d85/cache-headers.json` | 1033 | GIT | Synthetic measured evidence / explicit report link |
| `docs/design/screenshots/d85/course-1440-light.png` | 336629 | GIT | Synthetic measured evidence / explicit report link |
| `docs/design/screenshots/d85/course-320-dark-text200.png` | 122383 | GIT | Synthetic measured evidence / explicit report link |
| `docs/design/screenshots/d85/curriculum-1440-light.png` | 308258 | GIT | Synthetic measured evidence / explicit report link |
| `docs/design/screenshots/d85/curriculum-320-dark-text200.png` | 147351 | GIT | Synthetic measured evidence / explicit report link |
| `docs/design/screenshots/d85/curriculum-media-1440-dark.png` | 319755 | GIT | Synthetic measured evidence / explicit report link |
| `docs/design/screenshots/d85/dashboard-1440-light.png` | 333779 | GIT | Synthetic measured evidence / explicit report link |
| `docs/design/screenshots/d85/dashboard-320-dark-text200.png` | 152547 | GIT | Synthetic measured evidence / explicit report link |
| `docs/design/screenshots/d85/extra-final-results.json` | 914 | GIT | Synthetic measured evidence / explicit report link |
| `docs/design/screenshots/d85/final-synthetic-state.json` | 909 | GIT | Synthetic measured evidence / explicit report link |
| `docs/design/screenshots/d85/guards-final-results.json` | 4810 | GIT | Synthetic measured evidence / explicit report link |
| `docs/design/screenshots/d85/home-1440-light.png` | 427995 | GIT | Synthetic measured evidence / explicit report link |
| `docs/design/screenshots/d85/home-320-dark-text200.png` | 169387 | GIT | Synthetic measured evidence / explicit report link |
| `docs/design/screenshots/d85/impeccable-findings.json` | 1690 | GIT | Synthetic measured evidence / explicit report link |
| `docs/design/screenshots/d85/isolation-proof.json` | 729 | GIT | Synthetic measured evidence / explicit report link |
| `docs/design/screenshots/d85/layout-matrix-production.json` | 65570 | GIT | Synthetic measured evidence / explicit report link |
| `docs/design/screenshots/d85/layout-matrix.json` | 65570 | GIT | Synthetic measured evidence / explicit report link |
| `docs/design/screenshots/d85/learning-core-results.json` | 1121 | GIT | Synthetic measured evidence / explicit report link |
| `docs/design/screenshots/d85/learning-results.json` | 530 | GIT | Synthetic measured evidence / explicit report link |
| `docs/design/screenshots/d85/lesson-1440-light.png` | 239016 | GIT | Synthetic measured evidence / explicit report link |
| `docs/design/screenshots/d85/lesson-320-dark-text200.png` | 95521 | GIT | Synthetic measured evidence / explicit report link |
| `docs/design/screenshots/d85/login-1440-light.png` | 425896 | GIT | Synthetic measured evidence / explicit report link |
| `docs/design/screenshots/d85/login-320-dark-text200.png` | 164781 | GIT | Synthetic measured evidence / explicit report link |
| `docs/design/screenshots/d85/matrix-production-results.json` | 341 | GIT | Synthetic measured evidence / explicit report link |
| `docs/design/screenshots/d85/matrix-results.json` | 341 | GIT | Synthetic measured evidence / explicit report link |
| `docs/design/screenshots/d85/metadata-1440-light.png` | 312123 | GIT | Synthetic measured evidence / explicit report link |
| `docs/design/screenshots/d85/metadata-320-dark-text200.png` | 148276 | GIT | Synthetic measured evidence / explicit report link |
| `docs/design/screenshots/d85/overflow-after-320-en-light-text200.png` | 93340 | GIT | Synthetic measured evidence / explicit report link |
| `docs/design/screenshots/d85/overflow-after.json` | 69 | GIT | Synthetic measured evidence / explicit report link |
| `docs/design/screenshots/d85/overflow-before-320-en-light-text200.png` | 93232 | GIT | Synthetic measured evidence / explicit report link |
| `docs/design/screenshots/d85/overflow-before.json` | 347 | GIT | Synthetic measured evidence / explicit report link |
| `docs/design/screenshots/d85/preservation.json` | 838 | GIT | Synthetic measured evidence / explicit report link |
| `docs/design/screenshots/d85/production-dashboard-1440.png` | 334032 | GIT | Synthetic measured evidence / explicit report link |
| `docs/design/screenshots/d85/production-lesson-1440.png` | 215230 | GIT | Synthetic measured evidence / explicit report link |
| `docs/design/screenshots/d85/production-results.json` | 1348 | GIT | Synthetic measured evidence / explicit report link |
| `docs/design/screenshots/d85/profile-1440-light.png` | 296265 | GIT | Synthetic measured evidence / explicit report link |
| `docs/design/screenshots/d85/profile-320-dark-text200.png` | 109866 | GIT | Synthetic measured evidence / explicit report link |
| `docs/design/screenshots/d85/profile-completed-mobile.png` | 214622 | GIT | Synthetic measured evidence / explicit report link |
| `docs/design/screenshots/d85/public-results.json` | 771 | GIT | Synthetic measured evidence / explicit report link |
| `docs/design/screenshots/d85/publication-1440-light.png` | 336855 | GIT | Synthetic measured evidence / explicit report link |
| `docs/design/screenshots/d85/publication-320-dark-text200.png` | 140455 | GIT | Synthetic measured evidence / explicit report link |
| `docs/design/screenshots/d85/publication-results.json` | 1259 | GIT | Synthetic measured evidence / explicit report link |
| `docs/design/screenshots/d85/published-admin-1440.png` | 342149 | GIT | Synthetic measured evidence / explicit report link |
| `docs/design/screenshots/d85/quiz-10-of15-mobile.png` | 91516 | GIT | Synthetic measured evidence / explicit report link |
| `docs/design/screenshots/d85/quiz-11-of15-mobile.png` | 91297 | GIT | Synthetic measured evidence / explicit report link |
| `docs/design/screenshots/d85/quiz-1440-light.png` | 232436 | GIT | Synthetic measured evidence / explicit report link |
| `docs/design/screenshots/d85/quiz-320-dark-text200.png` | 85481 | GIT | Synthetic measured evidence / explicit report link |
| `docs/design/screenshots/d85/quiz-summary-after-320-en-light-text200.png` | 83431 | GIT | Synthetic measured evidence / explicit report link |
| `docs/design/screenshots/d85/quiz-summary-before-reconstructed-320-en-light-text200.png` | 84194 | GIT | Synthetic measured evidence / explicit report link |
| `docs/design/screenshots/d85/quiz-summary-comparison.json` | 461 | GIT | Synthetic measured evidence / explicit report link |
| `docs/design/screenshots/d85/reduced-home-320.png` | 162913 | GIT | Synthetic measured evidence / explicit report link |
| `docs/design/screenshots/d85/reduced-results.json` | 152 | GIT | Synthetic measured evidence / explicit report link |
| `docs/design/screenshots/d85/register-1440-light.png` | 441113 | GIT | Synthetic measured evidence / explicit report link |
| `docs/design/screenshots/d85/register-320-dark-text200.png` | 169300 | GIT | Synthetic measured evidence / explicit report link |
| `docs/design/screenshots/d85/registered-home-1440.png` | 442139 | GIT | Synthetic measured evidence / explicit report link |
| `docs/design/screenshots/d85/review-continuation-results.json` | 839 | GIT | Synthetic measured evidence / explicit report link |
| `docs/design/screenshots/d85/security-results.json` | 1731 | GIT | Synthetic measured evidence / explicit report link |
| `docs/design/screenshots/d85/stopped-ports-final.json` | 188 | GIT | Synthetic measured evidence / explicit report link |
| `docs/design/screenshots/d85/student-core-final.json` | 1293 | GIT | Synthetic measured evidence / explicit report link |
| `docs/design/screenshots/d85/student-reviewed-history.png` | 210234 | GIT | Synthetic measured evidence / explicit report link |
| `docs/design/screenshots/d85/student-submission-pending.png` | 221894 | GIT | Synthetic measured evidence / explicit report link |
| `docs/design/screenshots/d85/submissions-1440-light.png` | 341768 | GIT | Synthetic measured evidence / explicit report link |
| `docs/design/screenshots/d85/submissions-320-dark-text200.png` | 175056 | GIT | Synthetic measured evidence / explicit report link |
| `docs/design/screenshots/d85/tests-summary.json` | 522 | GIT | Synthetic measured evidence / explicit report link |

Явная команда только для выбранного evidence:

```sh
git add -- \
  docs/design/screenshots/d66/before.png \
  docs/design/screenshots/d66/browser-results.json \
  docs/design/screenshots/d66/final-assignment-320-en-text200.png \
  docs/design/screenshots/d66/final-pages.json \
  docs/design/screenshots/d66/final-profile-320-en-text200.png \
  docs/design/screenshots/d66/overflow-before.json \
  docs/design/screenshots/d80/assessment-390-ru-dark-text200.png \
  docs/design/screenshots/d80/build-chunks.json \
  docs/design/screenshots/d80/catalog-390-ru-dark-normal.png \
  docs/design/screenshots/d80/catalog-empty-390.png \
  docs/design/screenshots/d80/catalog-empty.json \
  docs/design/screenshots/d80/catalog-loading-1440.png \
  docs/design/screenshots/d80/catalog-server-error-1440.png \
  docs/design/screenshots/d80/course-1440-ru-dark-normal.png \
  docs/design/screenshots/d80/dashboard-1440-ru-dark-normal.png \
  docs/design/screenshots/d80/evidence-inventory.json \
  docs/design/screenshots/d80/footer-390-ru-text200.png \
  docs/design/screenshots/d80/footer.json \
  docs/design/screenshots/d80/guide-390-ru-dark-normal.png \
  docs/design/screenshots/d80/home-1440-ru-dark-normal.png \
  docs/design/screenshots/d80/home-reduced-390-ru-text200.png \
  docs/design/screenshots/d80/home-text200-diagnostic.json \
  docs/design/screenshots/d80/impeccable-detect.json \
  docs/design/screenshots/d80/interaction-results.json \
  docs/design/screenshots/d80/keyboard-login.json \
  docs/design/screenshots/d80/layout-results.json \
  docs/design/screenshots/d80/lesson-390-ru-dark-normal.png \
  docs/design/screenshots/d80/login-390-ru-dark-normal.png \
  docs/design/screenshots/d80/native-zoom.json \
  docs/design/screenshots/d80/network-paths.json \
  docs/design/screenshots/d80/performance.json \
  docs/design/screenshots/d80/profile-390-ru-dark-normal.png \
  docs/design/screenshots/d80/register-390-ru-dark-normal.png \
  docs/design/screenshots/d80/runtime-errors.json \
  docs/design/screenshots/d80/runtime-recheck.json \
  docs/design/screenshots/d80/states.json \
  docs/design/screenshots/d80/token-contrast.json \
  docs/design/screenshots/d81/after-smoke.json \
  docs/design/screenshots/d81/before.json \
  docs/design/screenshots/d81/matrix.json \
  docs/design/screenshots/d81/reduced.json \
  docs/design/screenshots/d81/upload-matrix.json \
  docs/design/screenshots/d81/upload-runtime.json \
  docs/design/screenshots/d82/01-clean.json \
  docs/design/screenshots/d82/02-dirty.json \
  docs/design/screenshots/d82/03-saving.json \
  docs/design/screenshots/d82/04-save-error.json \
  docs/design/screenshots/d82/05-retry-saved.json \
  docs/design/screenshots/d82/06-guide-open.json \
  docs/design/screenshots/d82/07-completion-failed.json \
  docs/design/screenshots/d82/08-completion-confirmed.json \
  docs/design/screenshots/d82/before.json \
  docs/design/screenshots/d82/console.json \
  docs/design/screenshots/d82/font-recheck.json \
  docs/design/screenshots/d82/interactions.json \
  docs/design/screenshots/d82/matrix.json \
  docs/design/screenshots/d82/motion/normal/report.json \
  docs/design/screenshots/d82/motion/reduced/report.json \
  docs/design/screenshots/d82/overflow-diagnosis.json \
  docs/design/screenshots/d82/overflow-texts.json \
  docs/design/screenshots/d82/reduced-feedback.json \
  docs/design/screenshots/d83/after-stage-repeat.json \
  docs/design/screenshots/d83/before-focus.json \
  docs/design/screenshots/d83/console-errors.json \
  docs/design/screenshots/d83/contrast-dom.json \
  docs/design/screenshots/d83/contrast-measurements.json \
  docs/design/screenshots/d83/keyboard-console.json \
  docs/design/screenshots/d83/keyboard-extra.json \
  docs/design/screenshots/d83/keyboard-results.json \
  docs/design/screenshots/d83/layout-matrix.json \
  docs/design/screenshots/d83/media-footer-results.json \
  docs/design/screenshots/d83/reduced-results.json \
  docs/design/screenshots/d83/stage-contrast-results.json \
  docs/design/screenshots/d83/stage-repeat.json \
  docs/design/screenshots/d83/zoom-probe.json \
  docs/design/screenshots/d84/ascii-final-renderer.json \
  docs/design/screenshots/d84/audio-results.json \
  docs/design/screenshots/d84/baseline-frames.json \
  docs/design/screenshots/d84/baseline-loads.json \
  docs/design/screenshots/d84/baseline-modules.json \
  docs/design/screenshots/d84/bundle-sizes.json \
  docs/design/screenshots/d84/catalog-experiment-loads.json \
  docs/design/screenshots/d84/paired-frames.json \
  docs/design/screenshots/d84/paired-loads.json \
  docs/design/screenshots/d84/reduced-results.json \
  docs/design/screenshots/d84/verification-layouts.json \
  docs/design/screenshots/d84/verification-results.json \
  docs/design/screenshots/d84/visibility-results.json \
  docs/instructor-studio/evidence/d71/after-1440-light.png \
  docs/instructor-studio/evidence/d71/after-390-dark.png \
  docs/instructor-studio/evidence/d71/before-1440-light.png \
  docs/instructor-studio/evidence/d71/before-390-dark.png \
  docs/instructor-studio/evidence/d71/browser-results.json \
  docs/instructor-studio/evidence/d71/reduced.json \
  docs/instructor-studio/evidence/d71-hotfix/before-runtime.json \
  docs/instructor-studio/evidence/d71-hotfix/preservation.json \
  docs/instructor-studio/evidence/d71-hotfix/runtime-results.json \
  docs/instructor-studio/evidence/d71-hotfix/verification.json \
  docs/instructor-studio/evidence/d72a/browser-results.json \
  docs/instructor-studio/evidence/d72a/dirty-editor.png \
  docs/instructor-studio/evidence/d72a/reproduction.json \
  docs/instructor-studio/evidence/d72b/additional-results.json \
  docs/instructor-studio/evidence/d72b/final-states-results.json \
  docs/instructor-studio/evidence/d72b/initial-interaction-attempt.json \
  docs/instructor-studio/evidence/d72b/layout-results.json \
  docs/instructor-studio/evidence/d72b/preservation.json \
  docs/instructor-studio/evidence/d72b/reduced-results.json \
  docs/instructor-studio/evidence/d72b/retry-results.json \
  docs/instructor-studio/evidence/d72b/verification-summary.json \
  docs/instructor-studio/evidence/d73/assessment-1440-dark-normal.png \
  docs/instructor-studio/evidence/d73/flows-continuation.json \
  docs/instructor-studio/evidence/d73/flows-first-attempt.json \
  docs/instructor-studio/evidence/d73/flows-results.json \
  docs/instructor-studio/evidence/d73/keyboard-session-results.json \
  docs/instructor-studio/evidence/d73/layout-results.json \
  docs/instructor-studio/evidence/d73/preservation.json \
  docs/instructor-studio/evidence/d73/recovered-pre-fix.json \
  docs/instructor-studio/evidence/d73/reduced-results.json \
  docs/instructor-studio/evidence/d73/review-refresh-error.json \
  docs/instructor-studio/evidence/d73/rubric-reduced-320-kk-dark-text200.png \
  docs/instructor-studio/evidence/d73/submissions-320-dark-text200.png \
  docs/instructor-studio/evidence/d73/submissions-390-light-normal.png \
  docs/instructor-studio/evidence/d73/verification.json \
  docs/instructor-studio/evidence/d74/attempts.json \
  docs/instructor-studio/evidence/d74/author-blocked-1440.png \
  docs/instructor-studio/evidence/d74/author-stale.png \
  docs/instructor-studio/evidence/d74/failure.txt \
  docs/instructor-studio/evidence/d74/keyboard.json \
  docs/instructor-studio/evidence/d74/layout-results.json \
  docs/instructor-studio/evidence/d74/navigation-results.json \
  docs/instructor-studio/evidence/d74/pending-review-results.json \
  docs/instructor-studio/evidence/d74/preservation.json \
  docs/instructor-studio/evidence/d74/publication-1440-dark-normal.png \
  docs/instructor-studio/evidence/d74/publication-results.json \
  docs/instructor-studio/evidence/d74/reduced-results.json \
  docs/instructor-studio/evidence/d74/review-reduced-320-kk-dark-text200.png \
  docs/instructor-studio/evidence/d74/reviews-320-dark-text200.png \
  docs/instructor-studio/evidence/d74/verification.json \
  docs/instructor-studio/evidence/d75/assessment-results.json \
  docs/instructor-studio/evidence/d75/assignment-320-dark-text200.png \
  docs/instructor-studio/evidence/d75/audio-bounded.json \
  docs/instructor-studio/evidence/d75/audio-final.json \
  docs/instructor-studio/evidence/d75/audio-state.json \
  docs/instructor-studio/evidence/d75/author-continuation-results.json \
  docs/instructor-studio/evidence/d75/author-failure.txt \
  docs/instructor-studio/evidence/d75/author-results.json \
  docs/instructor-studio/evidence/d75/before-results.json \
  docs/instructor-studio/evidence/d75/curriculum-media-1440.png \
  docs/instructor-studio/evidence/d75/dashboard-390-light-normal.png \
  docs/instructor-studio/evidence/d75/dashboard-performance.json \
  docs/instructor-studio/evidence/d75/dashboard-results.json \
  docs/instructor-studio/evidence/d75/evidence-inventory.json \
  docs/instructor-studio/evidence/d75/font-recheck.json \
  docs/instructor-studio/evidence/d75/footer.json \
  docs/instructor-studio/evidence/d75/keyboard.json \
  docs/instructor-studio/evidence/d75/layout-results.json \
  docs/instructor-studio/evidence/d75/media-diagnostics.json \
  docs/instructor-studio/evidence/d75/media-reopen-results.json \
  docs/instructor-studio/evidence/d75/metadata-320-dark-text200.png \
  docs/instructor-studio/evidence/d75/native-zoom.json \
  docs/instructor-studio/evidence/d75/network-paths.json \
  docs/instructor-studio/evidence/d75/publication-results.json \
  docs/instructor-studio/evidence/d75/reduced-results.json \
  docs/instructor-studio/evidence/d75/review-continuation-results.json \
  docs/instructor-studio/evidence/d75/runtime-errors.json \
  docs/instructor-studio/evidence/d75/security-extra.json \
  docs/instructor-studio/evidence/d75/session-switch-results.json \
  docs/instructor-studio/evidence/d75/shared-footer-390-ru-text200.png \
  docs/instructor-studio/evidence/d75/student-history-detail-1440.png \
  docs/instructor-studio/evidence/d75/student-review-failure.txt \
  docs/instructor-studio/evidence/d75/student-review-results.json \
  docs/instructor-studio/evidence/d75/video-play-result.json \
  docs/instructor-studio/evidence/d75/video-state.json \
  docs/design/screenshots/d85/assessment-1440-light.png \
  docs/design/screenshots/d85/assessment-1440.png \
  docs/design/screenshots/d85/assessment-320-dark-text200.png \
  docs/design/screenshots/d85/assessment-results.json \
  docs/design/screenshots/d85/author-results.json \
  docs/design/screenshots/d85/author-stale.png \
  docs/design/screenshots/d85/cache-headers.json \
  docs/design/screenshots/d85/course-1440-light.png \
  docs/design/screenshots/d85/course-320-dark-text200.png \
  docs/design/screenshots/d85/curriculum-1440-light.png \
  docs/design/screenshots/d85/curriculum-320-dark-text200.png \
  docs/design/screenshots/d85/curriculum-media-1440-dark.png \
  docs/design/screenshots/d85/dashboard-1440-light.png \
  docs/design/screenshots/d85/dashboard-320-dark-text200.png \
  docs/design/screenshots/d85/extra-final-results.json \
  docs/design/screenshots/d85/final-synthetic-state.json \
  docs/design/screenshots/d85/guards-final-results.json \
  docs/design/screenshots/d85/home-1440-light.png \
  docs/design/screenshots/d85/home-320-dark-text200.png \
  docs/design/screenshots/d85/impeccable-findings.json \
  docs/design/screenshots/d85/isolation-proof.json \
  docs/design/screenshots/d85/layout-matrix-production.json \
  docs/design/screenshots/d85/layout-matrix.json \
  docs/design/screenshots/d85/learning-core-results.json \
  docs/design/screenshots/d85/learning-results.json \
  docs/design/screenshots/d85/lesson-1440-light.png \
  docs/design/screenshots/d85/lesson-320-dark-text200.png \
  docs/design/screenshots/d85/login-1440-light.png \
  docs/design/screenshots/d85/login-320-dark-text200.png \
  docs/design/screenshots/d85/matrix-production-results.json \
  docs/design/screenshots/d85/matrix-results.json \
  docs/design/screenshots/d85/metadata-1440-light.png \
  docs/design/screenshots/d85/metadata-320-dark-text200.png \
  docs/design/screenshots/d85/overflow-after-320-en-light-text200.png \
  docs/design/screenshots/d85/overflow-after.json \
  docs/design/screenshots/d85/overflow-before-320-en-light-text200.png \
  docs/design/screenshots/d85/overflow-before.json \
  docs/design/screenshots/d85/preservation.json \
  docs/design/screenshots/d85/production-dashboard-1440.png \
  docs/design/screenshots/d85/production-lesson-1440.png \
  docs/design/screenshots/d85/production-results.json \
  docs/design/screenshots/d85/profile-1440-light.png \
  docs/design/screenshots/d85/profile-320-dark-text200.png \
  docs/design/screenshots/d85/profile-completed-mobile.png \
  docs/design/screenshots/d85/public-results.json \
  docs/design/screenshots/d85/publication-1440-light.png \
  docs/design/screenshots/d85/publication-320-dark-text200.png \
  docs/design/screenshots/d85/publication-results.json \
  docs/design/screenshots/d85/published-admin-1440.png \
  docs/design/screenshots/d85/quiz-10-of15-mobile.png \
  docs/design/screenshots/d85/quiz-11-of15-mobile.png \
  docs/design/screenshots/d85/quiz-1440-light.png \
  docs/design/screenshots/d85/quiz-320-dark-text200.png \
  docs/design/screenshots/d85/quiz-summary-after-320-en-light-text200.png \
  docs/design/screenshots/d85/quiz-summary-before-reconstructed-320-en-light-text200.png \
  docs/design/screenshots/d85/quiz-summary-comparison.json \
  docs/design/screenshots/d85/reduced-home-320.png \
  docs/design/screenshots/d85/reduced-results.json \
  docs/design/screenshots/d85/register-1440-light.png \
  docs/design/screenshots/d85/register-320-dark-text200.png \
  docs/design/screenshots/d85/registered-home-1440.png \
  docs/design/screenshots/d85/review-continuation-results.json \
  docs/design/screenshots/d85/security-results.json \
  docs/design/screenshots/d85/stopped-ports-final.json \
  docs/design/screenshots/d85/student-core-final.json \
  docs/design/screenshots/d85/student-reviewed-history.png \
  docs/design/screenshots/d85/student-submission-pending.png \
  docs/design/screenshots/d85/submissions-1440-light.png \
  docs/design/screenshots/d85/submissions-320-dark-text200.png \
  docs/design/screenshots/d85/tests-summary.json
```

### Исключения и backup plan

- `config/settings.py`, рабочая/QA SQLite, `.env`/credentials, `.venv`, node_modules, dist, .vite, .local-*/profiles/media/helper logs, backups и protected media — только локально, не checkpoint. Ignore rules не заменяют проверку index.
- `.agents/`, `skills-lock.json` — отдельные tooling materials, не runtime dependencies; owner review отдельно.
- Module4 audio/voice candidates/manifests/licensing/tests/scripts и Module5/113–115 production outputs — другая локальная работа; сохранить/архивировать отдельно, не считать disposable.
- screenshots/d3,d31,d32,d33,d4 и старые e2e-101848f/e2e-c7f9aa7 документы — вне этого D6–D8 checkpoint.
- Необычный `e modules 2-4 and inline learning media"`:4463байта/58строк ANSI-coloured terminal diffstat, не source/import. Сохранён, исключён; не удалялся.
- Для final MP4/VTT/audio masters/protected storage и liveSQLite нужна отдельная verified recovery backup вне Git с SHA256, manifest restoration paths и sample restore. Существующие P1J/дополнения не перезаписывать; до будущего checkpoint дополнительно сохранить последние D6–D8 sources и выбранные ARCHIVE_ONLY evidence. Этот read-only checkpoint audit не создаёт новый внешний backup и не утверждает свежесть старого.
- Browser runtime scripts нужны как opt-in source, но их private local bootstrap не включается целиком: перед one-command reproducibility оформить отдельный synthetic fixture/settings recipe, не переносить private QA databases.

Targeted scan предлагаемого набора:0JWT/provider-key/private-key matches; settings/databases/binaries-production исключены. Это не доказательство отсутствия любого возможного секрета в полной рабочей папке. Полный staged review/проверку актуальных blobs предстоит выполнить только после нового разрешения.
