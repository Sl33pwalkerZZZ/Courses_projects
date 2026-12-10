# D-phase closeout — Impeccable Doctor и безопасный Git preflight

Дата: 2026-12-09. Только чтение приложения/Git/рабочей БД. Единственное новое изменение в репозитории этого задания — данный отчёт. Ни setup/repair, ни staging/commit, ни F1 не выполнялись.

## 1. Точное состояние и вывод

- Ветка `design/d6-learning-profile`, HEAD `ab28f5fa67a51ba91f707981b6acf823776d037d`; index пуст. На старте48 modified tracked и127 untracked status entries (не число отдельных файлов). После создания отчёта ожидается128 untracked entries; все прежние bytes должны совпасть с исходным snapshot. Финальная проверка приведена в §10.
- Рабочая D-фаза технически готова к локальному checkpoint и owner review с ограничениями D8.5. Это не полная WCAG/cross-browser сертификация и не production release acceptance.
- Предложение D8.5 проверено, но не одобрено автоматически:98 core +243 selected evidence +328 archival =669 различных существующих файлов,47 tracked modified/622 untracked, ignored0. Размер100013114байт. Самый большой файл504393байта. Большие production binary/SQLite/settings туда не входят.
- Новый минимальный план: **A93 обязательных файла** (73 source/regression +20 документов, включая этот новый отчёт), **B26 optional** (6 browser harnesses +8PNG +12JSON). Остальные551 из669 прежних кандидатов — C, сохранить локально. Из прежних243 evidence предлагаются только20, не243. Это предложение, не разрешение staging.

## 2. Фактический Impeccable Doctor

Установленная skill распознана в текущей сессии (`impeccable`, `.agents/skills/impeccable/SKILL.md`, metadata4.10.0); локальный engine0.1.27 уже существует. Это разные версии skill package/engine, не доказанный конфликт. Прямого slash-command dispatcher tool нет, использован документированный поддерживаемый CLI equivalent, не shell-команда `/impeccable`:

```sh
IMPECCABLE_BIN=/home/almas/.impeccable/bin/0.1.27/impeccable .agents/skills/impeccable/scripts/impeccable doctor --json
```

Exit0. `projectRoot=repoRoot` текущего проекта; `isMonorepo=false`, `platform=web`, `productPath=PRODUCT.md`, `designPath=DESIGN.md`, `ruleRegistryAvailable=true`, `workspaces=[]`. Реальный findings output:

```json
[
  {
    "id": "design-sidecar-stale",
    "artifact": "design.json",
    "path": ".impeccable/design.json",
    "severity": "mention",
    "summary": "DESIGN.md was edited after .impeccable/design.json was generated, so the sidecar's ramps, shadows, motion tokens, and component snippets may contradict it.",
    "fix": "Offer `document` to refresh the sidecar, preserving DESIGN.md."
  },
  {
    "id": "design-md-sprawl",
    "artifact": "DESIGN.md",
    "path": "DESIGN.md",
    "severity": "route",
    "summary": "DESIGN.md is 14258 bytes, so `context` carries a map of it and agents read the whole file only for detail.",
    "fix": "Run `impeccable design-compact` to see DESIGN.md as its map and what that saves; show the person, and add `--write` only once they agree (the original moves to .impeccable/design-full.md)."
  }
]
```

После doctor0 изменённых/пропавших файлов в11704-file SHA-256 snapshot. Ни скачивания/установки, ни `--fix`, ни `context`, ни compact/write/setup/update не запускались. User read-only restriction имеет приоритет над skill рекомендацией автоматического ремонта.

| Находка | Значение и влияние | Предлагаемое действие после отдельного согласования | Install / repo writes |
|---|---|---|---|
| `design-sidecar-stale` / mention | DESIGN.md новее `.impeccable/design.json`; generated metadata может не отражать contrast/motion/current components. Это предупреждение точности контекста, не app runtime defect | Impeccable `document`: сверить и обновить sidecar, сохранив утверждённый DESIGN.md. Затем doctor и review diff | Новая установка не нужна; будет запись `.impeccable/design.json`, отдельно согласовать точный scope |
| `design-md-sprawl` / route |14258байт; context отдаёт карту, agent читает нужные разделы. Не ошибка парсинга и не запрет проверок | Отдельно запросить read-only `design-compact` proposal. `--write` только после согласия; возможный `.impeccable/design-full.md` учесть в review | Install не нужен; proposal без write, само compact/write изменит repo |

Не обнаружены missing/invalid config, buildPath, platform или rule-registry findings. `.impeccable/config.json` уже содержит `buildPath: code`. Doctor не доказывает hook installation во всех клиентах; read-only inspect config показывает local hook consent, но не live execution. Skill availability в текущем клиенте подтверждена, на другом клоне не гарантируется: `.agents/` и `skills-lock.json` пока untracked tooling, не runtime app dependencies. Их включение — отдельное решение владельца. Историческая Amethyst строка AGENTS.md расходится с DESIGN/PRODUCT; нынешний owner brief сохраняет Obsidian/Frost/Aqua. Исправлять AGENTS в этом задании запрещено.

## 3. Что перепроверено, а что только переиспользуется

- В этом closeout повторены Git/index/path/status/hash/sensitive-pattern/import-dependency/read-only SQLite integrity/FK/publication и doctor checks. Новых browser/tests/build прогонов нет: исходники не менялись.
- Предыдущие D8.5 результаты сохранены как предыдущие: frontend615PASS,focused359PASS; Django365PASS/1SKIP; отдельные32file-backed streaming tests пересекаются с основной suite. Lint0warnings/errors; buildPASS с503.64kB warning. Firefox compiled324layouts+3assertions, exit0;24HTTP security checks. Полный workflow/report: `docs/design/D8_5_FINAL_REGRESSION.md`.
- Независимые native `frontend_reviewer` и `security_reviewer` в этом задании выполнили read-only source/dependency/security reviews; тесты/браузеры сами не запускали. Оба не нашли подтверждённого checkpoint blocker. Pattern scans не заменяют исчерпывающий review/OCR.

## 4. A — required: exact staging manifest (93 файла)

Это file manifest, не staging-команды. T-M = tracked modified; U = untracked. Ни один путь не ignored. Все обязательные imports включены либо уже tracked в baseline. Source modifications — сохранённые D6–D8, не новые изменения closeout.

| Exact relative path | Status | Назначение / причина включения | Risk / dependency |
|---|---|---|---|
| `courses/test_attachments.py` | T-M | Regression streaming lifecycle на изолированной SQLite | Только tests; isolated DB/media обязательны |
| `courses/test_video.py` | T-M | Regression interrupted streaming/cleanup без отравления connection | Только tests; isolated DB/media обязательны |
| `frontend/src/components/HomeHero.css` | T-M | Reflow hero/управление размером декоративной зоны | Связанные source/CSS/helpers входят в A; session/API semantics сохранены |
| `frontend/src/components/LessonCourseSidebar.jsx` | T-M | Компактная навигация и сохранение completion states | Связанные source/CSS/helpers входят в A; session/API semantics сохранены |
| `frontend/src/components/LessonQuiz.css` | T-M | Читаемость quiz, focus, mobile map и исправленный перенос позиции | Связанные source/CSS/helpers входят в A; session/API semantics сохранены |
| `frontend/src/components/LessonQuiz.jsx` | T-M | Доступная карта вопросов и раскрываемые инструкции без смены scoring | Связанные source/CSS/helpers входят в A; session/API semantics сохранены |
| `frontend/src/components/ProfileLearningActivity.jsx` | T-M | Очистка прежнего UI-кода активности без смены API | Связанные source/CSS/helpers входят в A; session/API semantics сохранены |
| `frontend/src/components/instructor/LessonAttachmentManager.jsx` | T-M | File/placement feedback, доступные подписи и состояния | Связанные source/CSS/helpers входят в A; session/API semantics сохранены |
| `frontend/src/components/instructor/LessonSections.jsx` | T-M | Редактор существующих разделов и корректные подписи | Связанные source/CSS/helpers входят в A; session/API semantics сохранены |
| `frontend/src/components/instructor/SaveStatus.jsx` | U | Единые pending/success/failure сообщения сохранения | Связанные source/CSS/helpers входят в A; session/API semantics сохранены |
| `frontend/src/components/instructor/StudioCourseCollection.jsx` | T-M | Сканируемый список курсов и навигация | Связанные source/CSS/helpers входят в A; session/API semantics сохранены |
| `frontend/src/components/instructor/StudioDashboard.jsx` | T-M | Реальные очереди действий и course summary | Связанные source/CSS/helpers входят в A; session/API semantics сохранены |
| `frontend/src/components/instructor/StudioDraftScope.jsx` | U | Общая Studio draft/navigation protection | Связанные source/CSS/helpers входят в A; session/API semantics сохранены |
| `frontend/src/components/instructor/StudioShared.jsx` | T-M | Совместимые общие Studio controls/notices | Связанные source/CSS/helpers входят в A; session/API semantics сохранены |
| `frontend/src/components/instructor/studio-dashboard.css` | U | Dashboard hierarchy, responsive statistics и labels | Связанные source/CSS/helpers входят в A; session/API semantics сохранены |
| `frontend/src/components/instructor/studio-feedback.css` | U | Визуальные состояния SaveStatus/Notice и reduced motion | Связанные source/CSS/helpers входят в A; session/API semantics сохранены |
| `frontend/src/components/instructor/studioDraftContext.js` | U | Контекст регистрации и проверки dirty editor | Связанные source/CSS/helpers входят в A; session/API semantics сохранены |
| `frontend/src/components/instructor/useAssessmentDraft.js` | U | Assessment baseline/pending/error/newer-input guard | Связанные source/CSS/helpers входят в A; session/API semantics сохранены |
| `frontend/src/components/instructor/useCourseMetadataDraft.js` | U | Безопасный metadata draft/save и навигация | Связанные source/CSS/helpers входят в A; session/API semantics сохранены |
| `frontend/src/components/instructor/useLessonDraft.js` | T-M | Сохранение unsaved lesson при reload/pending save | Связанные source/CSS/helpers входят в A; session/API semantics сохранены |
| `frontend/src/components/instructor/useStudio.js` | T-M | Workspace reload не уничтожает существующие данные | Связанные source/CSS/helpers входят в A; session/API semantics сохранены |
| `frontend/src/components/landing/AsciiLearning.jsx` | T-M | Интеграция безопасного Canvas batching/font cache | Включать helper + caller + regression вместе |
| `frontend/src/components/learning/AIGuide.css` | T-M | Near-heading disclosure, reflow/focus/motion states | Связанные source/CSS/helpers входят в A; session/API semantics сохранены |
| `frontend/src/components/learning/AIGuide.jsx` | T-M | Доступный Guide disclosure/Escape/focus без смены API | Связанные source/CSS/helpers входят в A; session/API semantics сохранены |
| `frontend/src/components/learning/AssignmentInstructions.jsx` | T-M | Читаемая безопасная plain-text инструкция проекта | Связанные source/CSS/helpers входят в A; session/API semantics сохранены |
| `frontend/src/components/learning/AssignmentRubricFeedback.jsx` | U | История четырёх rubric scores/feedback по версии | Связанные source/CSS/helpers входят в A; session/API semantics сохранены |
| `frontend/src/components/learning/AssignmentSubmission.jsx` | T-M | Pending lock, сохранение draft при ошибке, history/a11y | Связанные source/CSS/helpers входят в A; session/API semantics сохранены |
| `frontend/src/components/learning/assignmentInstructions.css` | T-M | Reflow инструкции и rubric feedback | Связанные source/CSS/helpers входят в A; session/API semantics сохранены |
| `frontend/src/components/learning/mediaLessonReading.css` | T-M | Читаемость учебного материала и вложенных элементов | Связанные source/CSS/helpers входят в A; session/API semantics сохранены |
| `frontend/src/i18n/locales/en.json` | T-M | RU/KK/EN locale: реальные states, errors, labels и actions; согласованный key set | Все три locale включать вместе; API не меняется |
| `frontend/src/i18n/locales/kk.json` | T-M | RU/KK/EN locale: реальные states, errors, labels и actions; согласованный key set | Все три locale включать вместе; API не меняется |
| `frontend/src/i18n/locales/ru.json` | T-M | RU/KK/EN locale: реальные states, errors, labels и actions; согласованный key set | Все три locale включать вместе; API не меняется |
| `frontend/src/pages/LessonView.css` | T-M | Согласованный breakpoint/sidebar и reading hierarchy | Связанные source/CSS/helpers входят в A; session/API semantics сохранены |
| `frontend/src/pages/LessonView.jsx` | T-M | Размещение Guide/навигации с прежней lesson/session isolation | Связанные source/CSS/helpers входят в A; session/API semantics сохранены |
| `frontend/src/pages/Profile.css` | T-M | Profile hierarchy/partial states/responsive reflow | Связанные source/CSS/helpers входят в A; session/API semantics сохранены |
| `frontend/src/pages/Profile.jsx` | T-M | Независимые account/enrollments states, retry/session isolation | Связанные source/CSS/helpers входят в A; session/API semantics сохранены |
| `frontend/src/pages/instructor/Assessment.jsx` | T-M | Author quiz/assignment drafts, ошибки/проверка и save feedback | Связанные source/CSS/helpers входят в A; session/API semantics сохранены |
| `frontend/src/pages/instructor/CourseEditor.jsx` | T-M | Metadata/new-course pending/dirty workflow | Связанные source/CSS/helpers входят в A; session/API semantics сохранены |
| `frontend/src/pages/instructor/Curriculum.jsx` | T-M | Curriculum/lesson controls и сохранение черновика | Связанные source/CSS/helpers входят в A; session/API semantics сохранены |
| `frontend/src/pages/instructor/Publication.jsx` | T-M | Реальные readiness blockers, submission/review states и retry | Связанные source/CSS/helpers входят в A; session/API semantics сохранены |
| `frontend/src/pages/instructor/Submissions.jsx` | T-M | Submission revisions, review/rubric feedback и form states | Связанные source/CSS/helpers входят в A; session/API semantics сохранены |
| `frontend/src/pages/instructor/WordImport.jsx` | T-M | Import form pending/error presentation | Связанные source/CSS/helpers входят в A; session/API semantics сохранены |
| `frontend/src/pages/instructor/studio-assessments.css` | U | Assessment/review композиция и responsive controls | Связанные source/CSS/helpers входят в A; session/API semantics сохранены |
| `frontend/src/pages/instructor/studio-editors.css` | U | Metadata/curriculum/lesson editor hierarchy и reflow | Связанные source/CSS/helpers входят в A; session/API semantics сохранены |
| `frontend/src/pages/instructor/studio-publication.css` | U | Publication blockers, статусы/действия/permissions presentation | Связанные source/CSS/helpers входят в A; session/API semantics сохранены |
| `frontend/src/styles/graphite-landing.css` | T-M | Shared landing/footer reflow в нынешней Obsidian теме | Связанные source/CSS/helpers входят в A; session/API semantics сохранены |
| `frontend/src/styles/liquid-surfaces.css` | T-M | Сохранённые glass materials и доступный reflow | Связанные source/CSS/helpers входят в A; session/API semantics сохранены |
| `frontend/src/styles/v2-tokens.css` | T-M | Измеренный light-muted contrast #3B5365 | Связанные source/CSS/helpers входят в A; session/API semantics сохранены |
| `frontend/src/utils/asciiCanvas.js` | U | Canvas row batching, advance/font cache и per-glyph fallback | Включать helper + caller + regression вместе |
| `frontend/src/utils/profileLoading.js` | U | Независимая загрузка Profile с guard от stale session | Связанные source/CSS/helpers входят в A; session/API semantics сохранены |
| `frontend/src/utils/studioAssessmentDraft.js` | U | Assessment draft normalization/validation helpers | Связанные source/CSS/helpers входят в A; session/API semantics сохранены |
| `frontend/src/utils/studioCourseDraft.js` | U | Metadata draft normalization/dirty comparison | Связанные source/CSS/helpers входят в A; session/API semantics сохранены |
| `frontend/src/utils/studioPublication.js` | U | Publication response/readiness presentation helpers | Связанные source/CSS/helpers входят в A; session/API semantics сохранены |
| `frontend/src/utils/studioSaveFeedback.js` | U | Единый contract pending/saved/error/newer edits | Связанные source/CSS/helpers входят в A; session/API semantics сохранены |
| `frontend/tests/accessibility-contrast.test.mjs` | U | Токены/контраст и сохранённые семантические состояния | Штатные tracked helpers/fixtures; не требует live DB |
| `frontend/tests/ai-guide.test.mjs` | T-M | Guide disclosure/ошибки/cancel/session/focus | Штатные tracked helpers/fixtures; не требует live DB |
| `frontend/tests/ascii-canvas.test.mjs` | U | Canvas batching/fallback/font metrics | Штатные tracked helpers/fixtures; не требует live DB |
| `frontend/tests/assessment-readability.test.mjs` | U | Quiz/project hierarchy и compact summary reflow | Штатные tracked helpers/fixtures; не требует live DB |
| `frontend/tests/assignment-review.test.mjs` | T-M | Review rubric/history/инструкции | Штатные tracked helpers/fixtures; не требует live DB |
| `frontend/tests/assignment-submission.test.mjs` | T-M | Submit pending/draft/files/history/session regressions | Штатные tracked helpers/fixtures; не требует live DB |
| `frontend/tests/lesson-workspace.test.mjs` | T-M | Sidebar/Guide placement и reading contract | Штатные tracked helpers/fixtures; не требует live DB |
| `frontend/tests/motion-feedback.test.mjs` | U | Save/progress/disclosure/reduced-motion states | Штатные tracked helpers/fixtures; не требует live DB |
| `frontend/tests/profile-loading.test.mjs` | U | Partial failures/retry/logout/account switch | Штатные tracked helpers/fixtures; не требует live DB |
| `frontend/tests/studio-assessment-draft.test.mjs` | U | Assessment validation/pending/newer edits | Штатные tracked helpers/fixtures; не требует live DB |
| `frontend/tests/studio-assignment-authoring.test.mjs` | T-M | Сохранение существующей assignment authoring модели | Штатные tracked helpers/fixtures; не требует live DB |
| `frontend/tests/studio-course-draft.test.mjs` | U | Metadata draft/dirty/session regressions | Штатные tracked helpers/fixtures; не требует live DB |
| `frontend/tests/studio-dashboard-actions.test.mjs` | U | Ролевые очереди действий и реальные counts | Штатные tracked helpers/fixtures; не требует live DB |
| `frontend/tests/studio-dashboard-i18n.test.mjs` | U | Mounted i18n RU/KK/EN без raw keys | Штатные tracked helpers/fixtures; не требует live DB |
| `frontend/tests/studio-editor-ux.test.mjs` | U | Editor controls/feedback/section-file UX | Штатные tracked helpers/fixtures; не требует live DB |
| `frontend/tests/studio-publication-readiness.test.mjs` | T-M | CTA/readiness и текущий server contract | Штатные tracked helpers/fixtures; не требует live DB |
| `frontend/tests/studio-publication-state.test.mjs` | U | Failure/retry/pending/stale publication states | Штатные tracked helpers/fixtures; не требует live DB |
| `frontend/tests/upload-accessibility.test.mjs` | U | Labels/file controls/error associations/reflow | Штатные tracked helpers/fixtures; не требует live DB |
| `studio/test_publication_d74.py` | U | Server readiness/fingerprint/role/publication regression | Только tests; isolated DB/media обязательны |
| `DESIGN.md` | T-M | Текущая дизайн-система и проверенные contrast/reflow решения | Исторические links/границы: см. §5; не разрешает публикацию |
| `docs/design/D6_INTEGRATED_QA.md` | U | D6 integration и восстановленные/повторённые доказательства | Исторические links/границы: см. §5; не разрешает публикацию |
| `docs/design/D8_1_REFLOW_ACCESSIBILITY.md` | U | Reflow/text resizing результаты и ограничения | Исторические links/границы: см. §5; не разрешает публикацию |
| `docs/design/D8_2_MICROINTERACTIONS.md` | U | Назначение motion и проверка сохранения состояния | Исторические links/границы: см. §5; не разрешает публикацию |
| `docs/design/D8_3_ACCESSIBILITY_QA.md` | U | Контраст/native zoom/accessibility evidence и пробелы | Исторические links/границы: см. §5; не разрешает публикацию |
| `docs/design/D8_4_PERFORMANCE.md` | U | Измерения Canvas optimization и недоказанные perf claims | Исторические links/границы: см. §5; не разрешает публикацию |
| `docs/design/D8_5_FINAL_REGRESSION.md` | U | Полный итог QA, исходный широкий manifest и caveats | Исторические links/границы: см. §5; не разрешает публикацию |
| `docs/design/D8_BASELINE_AUDIT.md` | U | Исходный audit scope/приоритеты D8 | Исторические links/границы: см. §5; не разрешает публикацию |
| `docs/design/MOTION_REFERENCES.md` | U | Provenance/license решения без заимствования чужого кода | Исторические links/границы: см. §5; не разрешает публикацию |
| `docs/instructor-studio/d7-1-dashboard-ux.md` | U | Dashboard contracts/иерархия и результаты | Исторические links/границы: см. §5; не разрешает публикацию |
| `docs/instructor-studio/d7-1-visual-hotfix.md` | U | Реальный i18n/CSS cascade hotfix и проверка | Исторические links/границы: см. §5; не разрешает публикацию |
| `docs/instructor-studio/d7-2a-course-metadata-draft.md` | U | Metadata draft/pending/navigation evidence | Исторические links/границы: см. §5; не разрешает публикацию |
| `docs/instructor-studio/d7-2b-course-curriculum-ux.md` | U | Curriculum/sections/files UX и результаты | Исторические links/границы: см. §5; не разрешает публикацию |
| `docs/instructor-studio/d7-3-assessment-review-ux.md` | U | Assessment editor/review safety evidence | Исторические links/границы: см. §5; не разрешает публикацию |
| `docs/instructor-studio/d7-4-publication-readiness-permissions.md` | U | Server publication gates/roles и UI states | Исторические links/границы: см. §5; не разрешает публикацию |
| `docs/instructor-studio/d7-5-integrated-qa.md` | U | Полная Studio UI/API synthetic regression | Исторические links/границы: см. §5; не разрешает публикацию |
| `docs/project-memory/CURRENT_STATE.md` | T-M | Фактическое состояние D6–D8 и ограничения приёмки | Исторические links/границы: см. §5; не разрешает публикацию |
| `docs/project-memory/DECISIONS.md` | T-M | Долговременные draft/session/reflow/assessment решения | Исторические links/границы: см. §5; не разрешает публикацию |
| `docs/project-memory/ROADMAP.md` | T-M | Границы завершённых этапов и отдельно разрешаемых F-задач | Исторические links/границы: см. §5; не разрешает публикацию |
| `docs/project-memory/D_PHASE_CHECKPOINT_REVIEW.md` | U | Этот exact closeout manifest и разрешаемые следующие действия | Исторические links/границы: см. §5; не разрешает публикацию |

Итого A:47 tracked modified +46 untracked (включая данный отчёт);73 source/tests и20 design/docs. В A нет production backend изменений: Django paths —3 regression test files. Миграции/DB не меняются.

## 5. B — optional: небольшая выборка (26 файлов)

Ни один файл B не нужен для запуска приложения или полного unit test suite. Добавлять только после owner review. Все B untracked; PNG/JSON — generated synthetic QA evidence, не production lesson media. Для PNG нет исчерпывающего OCR/ручного просмотра всех пикселей; названные D8.5 представительские кадры просмотрены ранее.

| Exact relative path | Status | Назначение / причина optional inclusion | Risk / dependency |
|---|---|---|---|
| `frontend/tests/browser/microinteractions-runtime.mjs` | U | Opt-in real-browser regression helper для microinteractions | Нужны external synthetic fixture/settings/control middleware/IDs; dev `/src` imports. Не запускать против live localhost |
| `frontend/tests/browser/reflow-accessibility-runtime.mjs` | U | Opt-in real-browser regression helper для reflow-accessibility | Нужны external synthetic fixture/settings/control middleware/IDs; dev `/src` imports. Не запускать против live localhost |
| `frontend/tests/browser/studio-assessment-runtime.mjs` | U | Opt-in real-browser regression helper для studio-assessment | Нужны external synthetic fixture/settings/control middleware/IDs; dev `/src` imports. Не запускать против live localhost |
| `frontend/tests/browser/studio-dashboard-runtime.mjs` | U | Opt-in real-browser regression helper для studio-dashboard | Нужны external synthetic fixture/settings/control middleware/IDs; dev `/src` imports. Не запускать против live localhost |
| `frontend/tests/browser/studio-integrated-runtime.mjs` | U | Opt-in real-browser regression helper для studio-integrated | Нужны external synthetic fixture/settings/control middleware/IDs; dev `/src` imports. Не запускать против live localhost |
| `frontend/tests/browser/studio-publication-runtime.mjs` | U | Opt-in real-browser regression helper для studio-publication | Нужны external synthetic fixture/settings/control middleware/IDs; dev `/src` imports. Не запускать против live localhost |
| `docs/design/screenshots/d85/home-1440-light.png` | U | Представительский UI кадр для owner visual review; 427995 bytes | Synthetic generated PNG; не функциональная runtime зависимость |
| `docs/design/screenshots/d85/dashboard-1440-light.png` | U | Представительский UI кадр для owner visual review; 333779 bytes | Synthetic generated PNG; не функциональная runtime зависимость |
| `docs/design/screenshots/d85/lesson-320-dark-text200.png` | U | Представительский UI кадр для owner visual review; 95521 bytes | Synthetic generated PNG; не функциональная runtime зависимость |
| `docs/design/screenshots/d85/profile-320-dark-text200.png` | U | Представительский UI кадр для owner visual review; 109866 bytes | Synthetic generated PNG; не функциональная runtime зависимость |
| `docs/design/screenshots/d85/assessment-320-dark-text200.png` | U | Представительский UI кадр для owner visual review; 147671 bytes | Synthetic generated PNG; не функциональная runtime зависимость |
| `docs/design/screenshots/d85/publication-1440-light.png` | U | Представительский UI кадр для owner visual review; 336855 bytes | Synthetic generated PNG; не функциональная runtime зависимость |
| `docs/design/screenshots/d85/quiz-summary-before-reconstructed-320-en-light-text200.png` | U | Представительский UI кадр для owner visual review; 84194 bytes | Synthetic generated PNG; BEFORE явно реконструирован прежним CSS, не original capture |
| `docs/design/screenshots/d85/quiz-summary-after-320-en-light-text200.png` | U | Представительский UI кадр для owner visual review; 83431 bytes | Synthetic generated PNG; не функциональная runtime зависимость |
| `docs/design/screenshots/d85/tests-summary.json` | U | Предыдущие test/lint/build totals; 522 bytes | Предыдущее D8.5 evidence; не новый прогон/не live learner records |
| `docs/design/screenshots/d85/guards-final-results.json` | U | 39 уникальных dirty/pending/session assertions; 4810 bytes | Предыдущее D8.5 evidence; не новый прогон/не live learner records |
| `docs/design/screenshots/d85/security-results.json` | U | 24 фактических HTTP access/revoke checks; 1731 bytes | Предыдущее D8.5 evidence; не новый прогон/не live learner records |
| `docs/design/screenshots/d85/matrix-production-results.json` | U | Final compiled324layouts/3assertions, consoleErrors=[]; 341 bytes | Предыдущее D8.5 evidence; не новый прогон/не live learner records |
| `docs/design/screenshots/d85/layout-matrix-production.json` | U | Полные размеры324layouts, reduced matrix не полный Cartesian всех языков; 65570 bytes | Предыдущее D8.5 evidence; не новый прогон/не live learner records |
| `docs/design/screenshots/d85/final-synthetic-state.json` | U | Synthetic quiz attempts/project92/progress100/certificates0; 909 bytes | Предыдущее D8.5 evidence; не новый прогон/не live learner records |
| `docs/design/screenshots/d85/production-results.json` | U | Чистый production auth/route smoke; 1348 bytes | Предыдущее D8.5 evidence; не новый прогон/не live learner records |
| `docs/design/screenshots/d85/quiz-summary-comparison.json` | U | 321/308→308/308 и честная реконструкция BEFORE; 461 bytes | Предыдущее D8.5 evidence; не новый прогон/не live learner records |
| `docs/design/screenshots/d85/overflow-before.json` | U | Исходная DOM/TextRange причина overflow; 347 bytes | Предыдущее D8.5 evidence; не новый прогон/не live learner records |
| `docs/design/screenshots/d85/overflow-after.json` | U | Проверенные итоговые границы/перенос; 69 bytes | Предыдущее D8.5 evidence; не новый прогон/не live learner records |
| `docs/design/screenshots/d85/preservation.json` | U | D8.5 hash baseline и пределы охвата; 838 bytes | Предыдущее D8.5 evidence; не новый прогон/не live learner records |
| `docs/design/screenshots/d85/stopped-ports-final.json` | U | Закрыты все7созданных тестовых портов; 188 bytes | Предыдущее D8.5 evidence; не новый прогон/не live learner records |

Вся optional evidence выборка20файлов занимает1696446байт (8PNG/1619312байт +12JSON); это замена прежнему широкому предложению243, не автоматическое включение.

**Документальная переносимость:**19 старых core docs содержат105 локальных Markdown links к104уникальным targets; два targets — существующие каталоги. Все targets есть в рабочей папке; минимальная Git-выборка не переносит полные screenshot-серии/HTML motion players. Поэтому часть старых image-links в чистом clone без локального evidence archive будет недоступна. Это не missing runtime/test dependency. Владелец выбирает: принять исторические отчёты как archive-index с локальным дополнением либо позднее отдельно утвердить конкретные linked assets; нельзя объявлять все связанные медиа обязательными ради рабочей сборки. Старые команды/широкий manifest D8.5 не выполнять автоматически; этот closeout — более узкое предложение, без переписывания исторического отчёта.

Не включать `docs/design/screenshots/d85/isolation-proof.json` в минимальную выборку: это initial environment metadata с6портами и абсолютными локальными paths; последний clean-profile run добавил9490. Final7-port proof в B отражает итог. Исправления старого evidence не делались.

## 6. C / D / E — исключения, всё сохранить

Для каждого из669старых candidate paths проверены existence, resolved repo containment, tracked/untracked/ignored status, byte size, file type и text-secret patterns. Группы A/B не пересекаются; остальные551candidate относятся кC. Все551— untracked generated QA evidence; прежние223из243selected плюс328archive-only. Полный исходный поимённый список и размеры остаются в D8.5 таблице; выборка B выше явно исключает все остальные entries, включая full PNG matrices, HTML motion players и старые measurement JSON. Данный отчёт не превращает эти данные в disposable и не создаёт архив.

| Group | Exact path / subtree | Причина / действие |
|---|---|---|
| C | `docs/design/screenshots/d66/`, `docs/design/screenshots/d80/`, `docs/design/screenshots/d81/`, `docs/design/screenshots/d82/`, `docs/design/screenshots/d83/`, `docs/design/screenshots/d84/` | Полные старые synthetic QA series сохранить локально; в B выбран только небольшой D8.5 набор |
| C | `docs/instructor-studio/evidence/` | Полные D7 QA captures/measurements и motion players; локальный архив, не включать автоматически |
| C | `docs/design/screenshots/d85/` за исключением20точных B paths | Сохранённые intermediate/full visual/extra evidence; не required checkpoint |
| C | `docs/design/screenshots/d3/`, `docs/design/screenshots/d31/`, `docs/design/screenshots/d32/`, `docs/design/screenshots/d33/`, `docs/design/screenshots/d4/` | Предыдущие этапы, вне D6–D8 checkpoint |
| C | `docs/instructor-studio/e2e-101848f-real-api.md`, `docs/instructor-studio/e2e-c7f9aa7-real-api.md` | Историческая S-фаза, не новые зависимости D6–D8 |
| C | `course_assets/module_4/`, `courses/test_module4_audio.py`, `scripts/generate_module_4_audio.py`, `docs/courses/media-module-4-legacy-assets.json`, `docs/courses/module-4-audio-demonstrations.md`, `docs/courses/module-4-cleanup-inventory.json`, `docs/courses/module-4-elevenlabs-provenance.json`, `docs/courses/module-4-rnnoise-COPYING.txt`, `docs/courses/module-4-rnnoise-license-audit.json` | Важные source/audio/licensing другой работы; не трогать/не считать disposable, отдельный checkpoint/archive scope |
| C | `course_assets/module_5/m5-l13-v1-production/narration-preview.wav`, `video-production/lesson-114-production/out/`, `video-production/lesson-114-production/public/f1-speech.wav`, `video-production/lesson-115-production/audio/music/`, `video-production/lesson-115-production/audio/narration/`, `video-production/lesson-115-production/audio/narration_sentences/` | Production masters/intermediates/preview вне данного source checkpoint; отдельный verified media recovery backup |
| D | `config/settings.py` | Единственный modified tracked path вне requiredA; локальная конфигурация, не включать/не менять |
| D | `db.sqlite3`, `backups/`, `media/`, `public-media/`, `.env`, `.env.*`, `.local-django-secret*` | DB/private data/media/credentials, в том числе ignored; contents не публиковать/не включать. Backup contents не читались |
| D | `.local-cinematic-qa/`, `.local-d73-qa-20261203/`, `.local-d74-qa-20261203/`, `.local-d75-qa-20261204/`, `.local-d80-qa-20261204/`, `.local-d81-qa-20261207/`, `.local-d82-qa-20261207/`, `.local-d83-qa-20261208/`, `.local-d84-qa-20261208/`, `.local-d85-qa-20261209/`, `.local-video-test/` | Environment-specific QA SQLite/media/profiles/helpers/credentials/logs/build, не source runtime; не переносить ради видимой воспроизводимости |
| D | `.venv/`, `.vite/`, `frontend/dist/`, `frontend/node_modules/`, `video-production/lesson-114-production/node_modules`, `video-production/lesson-115-production/node_modules` | Dependencies/caches/build outputs, не checkpoint |
| D | `.impeccable/config.local.json`, `.impeccable/questions/` | Developer consent/local state; не предлагались в checkpoint. Tool metadata исправлять только отдельно |
| E | `.agents/`, `skills-lock.json` | Tooling source/provenance требует отдельного owner review; current skill recognition не означает эти untracked files обязательны для app |
| E | `e modules 2-4 and inline learning media"` |4463байта/58строк terminal ANSI diffstat из прежнего audit; не import/source. Назначение создания неизвестно, сохранить, не удалять/не включать |

`.gitignore` не защищает уже tracked settings и не исключает все `.local-*`, backups, node_modules под video-production; это отдельный owner-approved hygiene вопрос, не разрешение менять ignore сейчас. Никогда не использовать broad staging. PNG/JSON с корректным путём не становятся автоматически безопасными только из-за расширения.

## 7. Зависимости и воспроизводимость

- Native frontend reviewer проверил181relative JS/React/CSS import: всё разрешается к tracked baseline либо98core; нет пропущенных required untracked modules. Все47modified tracked candidates входят вA; `config/settings.py` исключён. Все73required source/test paths сохранены.
- Шесть B harnesses не импортируются и не читаются `fs.readFile` обычными `frontend/tests/*.test.mjs`; их отсутствие не ломает unit suite. Но standalone browser E2E из clean clone не готов: synthetic IDs, isolation/control middleware/files/assets и `/src` dev imports требуют отдельно оформленной portablefixture. Это реальный F3/testing gap, не повод включить private QA БД.
- Уже tracked: `frontend/package.json`, `frontend/package-lock.json`, `requirements.txt`, `frontend/tests/helpers/vite.mjs`, `frontend/tests/fixtures/course8Source.json`, `studio/tests.py`, штатные Django migrations32files. Изменённых/новых миграций и package manifests нет; dependency upgrades не нужны.
- Application/unit reproducibility ≠ полная переносимость screenshot links ≠ one-command browser fixture. Production environment secrets/storage/deployment остаются отдельными F6/F7 gates.
- Целевой scan всех669candidate files:0JWT/private-key/provider-key/literal-password matches. Max504393bytes; нет large generated lesson media. Native security review отдельно проверил98core+27D8.5JSON:0secret matches; среди243предложенных evidence нет DB/settings/backups/env/media. Это pattern scan, не доказательство отсутствия любого возможного секрета; полного OCR нет.

## 8. Сохранность и границы подтверждения

- SQLite открывалась исключительно `file:...?...mode=ro`; `integrity_check=ok`, foreign-key violations0. Прочитаны только course publication flags8=true,10=false, без student/submission records.
- Рабочая SQLite SHA256 `08c1a5333e96a28a5ffae7290666dedcf2a417c9a20042937cb0ed0292566491`; settings SHA256 `51f5bee5eab4ae1202fe5dbd813e3d22de43389bf228f71a85d51f748c1f3bac`. Совпадают с началом closeout и D8.5 preservation; эти же значения подтверждены сохранённым D7.4 record (DB baseline от D7.3). Следовательно Course8 content внутри этой неизменной DB не менялось за подтверждённый интервал. Отдельного побайтового baseline всей БД до самого начала D6 в этом задании не установлено; не выдаём поздний snapshot за доказательство всей истории D0–D8.
- В Git diff нет canonical sources/course assets/certificate production changes; есть только tests изbackend. Реальные media не открывались для изменения; полного нового hash inventory ignored media нет. Production server/database state недоступны и не заявляются проверенными.
- Текущий process certificate opt-in отсутствует/false; `config/settings.py` требует DEBUG и `AI_COURSES_ENABLE_CERTIFICATES=1`, `config/production.py` явноfalse; D8.5isolated checks доказали issuance disabled/certificates0. Настройки не импортировались, чтобы не создавать signing-key/caches. Флаг уже запущенного чужого процесса и реального deployment этим не подтверждён.
- Локальный release ref=`ab28f5fa67a51ba91f707981b6acf823776d037d`, master=`81ab6c596106396505c3450b75ea6850c4111c18`; reflog показывает последние изменения2026-11-26 и2026-10-02соответственно. Refs/index/status сверены до/после. Remote/GitHub/deployment не опрашивались и не изменялись.

## 9. Безопасная структура будущего checkpoint и gates

Лучше2coherent local commits, чем деление locale/sharedCSS по историческим фазам. Первый — все73A source/tests, `feat: finalize learning and instructor workspace reliability`. Второй —20A design/docs, `docs: close out D-phase regression and checkpoint review`. Если владелец отдельно выбираетB:6harnesses относятся кпервому,20evidence — ковторому; всего119paths вместо341. Возможен один атомарный93-file commit, но два отделяют executable changes от исторических отчётов. Ни один вариант сейчас не разрешён к выполнению.

Перед будущим staging: новое явное разрешение; повторить HEAD/index/status и review точных working bytes, проверить latestverified external source backup (этот closeout не создаёт/не утверждает свежесть старого backup), определить Bнабор/доступность исторических image-links; затем только explicit paths, полный staged diff/secret scan/diffcheck и отдельная авторизация commit. Нельзя использовать старую широкую команду D8.5 или включать config/settings.py. Точные paths — таблицыA/B, никаких wildcard recommendations.

| Ограничение | Local checkpoint | Начало F1 после разрешения | Final production release |
|---|---|---|---|
| Chromium не проверен в D8.5 | Не blocker сохранения source; явная оговорка | Не blocker редакционного F1 | Cross-browser QA остаётся release gate до проверки/явного принятия риска |
| Screen reader не проверен / Guide live announcement risk | Не доказанный дефект; документировать | Не blocker metadata F1 | Реальная AT/keyboard проверка нужна; WCAG claim недопустим |
| Реальные mobile hardware/touch не проверены | Не blocker | Не blocker | Нужен representative device pass/принятие риска |
| Field Web Vitals/sustainedFPS не измерены | Не blocker | Не blocker | Измерение/budget и monitoring до perf promises |
| Main503.64kB warning | Не test failure, не blocker | Не blocker | Оценить загрузку/сеть, без искусственного повышения threshold |
| Missing explicit cache headers personal APIs | Не выявлена утечка; сохранение существующего code допустимо | Не связано с редакционным F1 | F6review/hardening deployment caching до публичного release |
| Единичный dev Login import error | Не воспроизведён в cleancompiled, не подтверждённый release blocker | Не blocker | Повторить smoke на реальном deployment, не объявлять исправленным |
| Browser synthetic bootstrap непереносим | Source/unit checkpoint готов, fullE2Eне обещать | Не blocker metadata | F3/testingrecipe нужен для повторяемой release QA |
| Impeccable sidecar stale / DESIGN sprawl | Не влияет на app compile/API; не blocker | Читать DESIGN напрямую, refresh отдельно | Не production runtime requirement |
| Полные исторические screenshot links остаются local | Не source/test blocker; owner выбирает архив/optional paths | Не blocker | Не заменяет release evidence; ограничение документальной переносимости |

Нужно решение владельца о принятии Dvisual evidence/ограничений, точном A/Bfile set, варианте commits, отдельных Impeccable repairs и начале F1. F1 можно начинать после явного разрешения как отдельную задачу; это не разрешает публикацию. Course10 publicationF4 и certificate settingsF2 отдельны; F5RAG/F6/F7не начаты.

## 10. Финальная проверка closeout

Финальный read-only hash/status/ref/index check:11704исходных файлов, changed0/missing0; все branch refs совпадают; index пуст. Единственный добавленный path — данный отчёт; статус48modified tracked/128untracked entries, staging/commit/push0. `git diff --check` и `git diff --cached --check` завершились с exit0. Временные audit snapshots/doctor output/scripts находятся вне repo в `/tmp`, не предлагаются в Git. Тестовые серверы не запускались; существующие QA-артефакты/бэкапы не удалялись.
