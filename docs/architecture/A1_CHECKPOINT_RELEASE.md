# A1 checkpoint и воспроизводимость — 2026-12-22

## Scope

Ветка `design/d6-learning-profile`, исходный HEAD `01579c0`. Два логических
checkpoint commits: A1 source/tests/mock launcher и документация. Owner разрешил
обычный push только этой ветки. Master/release не меняются; production не активируется.

A1.1–A1.6 остаётся isolated read-only single-worker pilot. Исторический live proof
описан в A1 QA/provider report:9/9attempts исчерпаны. В этой операции **0 новых live**.
Raw traces/диагностические JSON/screenshots и mutable ledger/lock оставлены локально,
не опубликованы автоматически. Tiny legacy fixtures — отдельные неизменные synthetic
снимки, необходимые для SHA recovery-regressions; не operational budget.

## Свежие проверки из чистого исходного snapshot

Snapshot: `git archive 01579c0` + только перечисленные ниже A1 blobs. Локальная
правка `config/settings.py` не скопирована. Отдельный Python3.13 venv с установкой
`pip install -r requirements.txt`, отдельные node_modules через `npm ci --ignore-scripts`.
Никакие working node_modules/dependencies не переписаны. Django6.1/DRF3.18/Pillow12.3/
Reportlab4.5.1 установлены; `pip check` — PASS. Node24.21.0. После добавления launcher
теста он отдельно проверен в том же чистом snapshot.

| Проверка | Выполнено сейчас |
|---|---|
| Frontend focused Agent Activity/session/Guide |78PASS/0FAIL |
| Full frontend `node --test --test-isolation=none tests/*.test.mjs` |666PASS/0FAIL/0SKIP |
| `npm run lint` |PASS |
| `npm run build` |PASS; main516.64kB/gzip154.03, прежний>500kB warning |
| Backend command ниже |295run,294PASS/1SKIP/0FAIL |
| `scripts.agent_demo.test_demo` |4PASS; root/private-directory/network-guard boundaries |
| `manage.py check` |0issues |
| `makemigrations --check --dry-run` |No changes detected |
| MOCK launcher на свежей SQLite |Architect9events/Tutor13events; owner isolationPASS |
| Actual Django/Vite/worker HTTP |JWT login, frontend MOCK banner, Tutor succeeded13events, other owner404 |
| Working SQLite |SHA unchanged, integrityOK/FK0; Course8published/Course10draft |
| Local settings / operational ledger+lock |SHA unchanged |

Backend (отдельные `scripts.agent_demo.settings`, внешний root и случайный QAsecret):

```bash
python -B manage.py test agent_core.tests courses.tests courses.test_ai_guide   courses.test_f0_access courses.test_course_cache courses.test_attachments   courses.test_video users.test_password_reset progress.test_assignment_submissions   progress.test_selection_maps studio.test_assignment_reviews quizzes.tests   certificates.tests certificates.test_pdf --noinput --verbosity 1
python -B -m unittest scripts.agent_demo.test_demo -v
```

Первый широкий запуск ошибочно указал два отсутствующих test module name:
`courses.test_lesson_attachments`/`courses.test_video_playback` —2 import errors.
После сверки имён выполнен полный корректный295run выше; ошибки не скрыты и
assertions не ослаблялись. Первый sandbox launcher boundary test не смог создать
socket; повтор с разрешённым обычным выполнением прошёл4/4 без сетевой отправки.
Frontend font/subprocess и Django loopback/process тесты также выполнялись в
разрешённом окружении. Изолированные test DB уничтожены штатным test runner,
никакие старые локальные артефакты не удалялись.

Браузерная A1 acceptance из прежнего QA — **историческая**, не новая проверка этого
checkpoint. Сейчас дополнительно выполнен реальный HTTP прогон новых mock services,
не заявляется новый браузерный/Chromium/performance/AT acceptance.

## Security и зависимости

Независимый native `security_reviewer` прочитал A1 исходники/fixtures/frontend/docs,
пять новых относительно origin/release commits, raw evidence и новый launcher.
Блокеров checkpoint не найдено. Raw diagnostics не содержат найденных credentials,
но остаются локально по принципу минимизации публикации.

`npm audit` текущего lockfile: **6 findings —1moderate,4high,1critical**:
axios/high, follow-redirects/high, react-router/high, react-router-dom/moderate,
source-map-js/high, vite/critical. Пакеты не обновлялись автоматически. Это отдельный
security triage/production blocker, не доказательство эксплуатации в текущем pilot.
Нужны advisory review, исправленный lockfile и regression до публичного rollout.
Подробный registry JSON сохранён только в приватном временном QA root.

Дополнительные blockers: F1 незавершён, F2 решения/issuer/trusted origin, SMTP/durable
queue/shared limiter, HTTPS/private storage/backups/restore, runtime retention/consent,
new budget approval и worker supervision. Не объявлять production готовым по тестам.

## Ветки и безопасный master

После fetch все13 remote branch tips проверены. Все remote feature/design/fix/chore
ветки и `release/ai-courses-v1` являются предками исходного01579c0. Исключение:
`origin/master`31b1713 —1уникальный merge commit (PR#1), текущая ветка имеет56уникальных
commits до нового checkpoint. Дерево31b1713 идентично `origin/frontend/neo-academic-ui`
abc464c; его родители уже присутствуют в истории текущей ветки. Сам merge commit
нельзя просто затереть. Список остальных проверенных веток:

- chore/codex-agent-setup
- design/ai-courses-v2
- design/amethyst-motion
- feature/course-detail-ui
- feature/enrollment-approval
- feature/interactive-quizzes
- feature/lesson-workspace
- feature/profile-analytics
- fix/account-session-isolation
- fix/protected-lesson-media
- frontend/neo-academic-ui
- release/ai-courses-v1

После checkpoint две новые записи добавятся только к текущей ветке. Следующий шаг:
отдельно разрешённый PR в существующий master, reviewed tree diff, обновлённые CI и
backup, затем обычный merge с сохранением обеих историй. Перед ним заново fetch и
проверка новых изменений deployment ветки. В этой задаче merge, force, удаление веток,
смена default branch, публикация курса и deployment не выполняются.

## Исключённые материалы

`config/settings.py`, рабочие DB/.env/secret files, backups, media/аудио/MP4,
QA directories/caches/node_modules, operational ledger/locks, raw diagnostics и
screenshots; также несвязанные локальные Module4 production и прежние browser helpers.
Они не удалены. Для восстановления source достаточно Git; media/SQLite/ledger требуют
отдельного приватного backup и approved restore. Исторические P1J backup не заменяют
актуальную копию нового ledger. Не выдавать temporary /tmp за durable backup.

## Точный checkpoint manifest

### Исходники и регрессии — 45

```text
agent_core/__init__.py
agent_core/apps.py
agent_core/feasibility.py
agent_core/live_budget.py
agent_core/live_proof.py
agent_core/management/__init__.py
agent_core/management/commands/__init__.py
agent_core/management/commands/agent_worker.py
agent_core/migrations/0001_initial.py
agent_core/migrations/__init__.py
agent_core/models.py
agent_core/providers/__init__.py
agent_core/providers/base.py
agent_core/providers/deadline.py
agent_core/providers/groq.py
agent_core/providers/pricing.py
agent_core/qa_settings.py
agent_core/registry.py
agent_core/runner.py
agent_core/state.py
agent_core/tests/__init__.py
agent_core/tests/fixtures/legacy_denial.json
agent_core/tests/fixtures/legacy_usage.json
agent_core/tests/test_deadline.py
agent_core/tests/test_legacy_recovery.py
agent_core/tests/test_provider.py
agent_core/tests/test_runtime.py
agent_core/urls.py
agent_core/views.py
agent_core/worker.py
config/agent_runtime.py
frontend/src/App.jsx
frontend/src/pages/Profile.jsx
frontend/src/pages/AgentActivity.jsx
frontend/src/pages/AgentActivity.css
frontend/src/utils/agentActivity.js
frontend/tests/agent-activity.test.mjs
frontend/src/i18n/locales/ru.json
frontend/src/i18n/locales/kk.json
frontend/src/i18n/locales/en.json
scripts/agent_demo/launch.py
scripts/agent_demo/runtime.py
scripts/agent_demo/settings.py
scripts/agent_demo/vite.config.mjs
scripts/agent_demo/test_demo.py
```

### Документация — 13

```text
README.md
docs/architecture/A1_1_FEASIBILITY_PLAN.md
docs/architecture/A1_AGENT_CORE_IMPLEMENTATION.md
docs/architecture/A1_EXECUTION_STATUS.md
docs/architecture/A1_INTEGRATED_QA.md
docs/architecture/A1_PROVIDER_FEASIBILITY.md
docs/architecture/A1_WORKER_OPERATIONS.md
docs/architecture/A1_CHECKPOINT_RELEASE.md
docs/project-memory/AI_INTEGRATIONS.md
docs/project-memory/ARCHITECTURE.md
docs/project-memory/CURRENT_STATE.md
docs/project-memory/DECISIONS.md
docs/project-memory/ROADMAP.md
```
