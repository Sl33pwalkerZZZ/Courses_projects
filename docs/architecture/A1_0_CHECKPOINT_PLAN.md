# A1.0 — точный checkpoint plan и сохранность

2026-12-21. **План; staging/commits не выполнялись.**
Branch `design/d6-learning-profile`, HEAD `5eaa04bafcbb2bf6aa32b84eb3310f9a0838a65b`.
Исходный index пуст, 16 modified tracked +91 grouped untracked entries.
Porcelain SHA-256 `671deb8c16d90cc1eda8f38be92b3f4564455f88b24bb8fc73bb9468e7e72c55`
совпадает с A0; неожиданных application changes нет.

## Before-state

Временный audit record `/tmp/ai-a10-baseline-_8q9p_3p/`:
`files.json` — 11843 path entries (tracked + git-visible untracked + working DB +
media tree), SHA-256/size regular files и symlink targets; `status.bin`, `index.bin`,
`refs.bin`, `diff.bin`, `identity.json`. Это **не recovery backup**; /tmp может исчезнуть.
Private contents сюда не копируются. Полная byte inventory ignored файлов вне media,
recovery backup integrity и содержимое node_modules здесь не проверяются.

Protected SHA-256 до/после:

- SQLite: `08c1a5333e96a28a5ffae7290666dedcf2a417c9a20042937cb0ed0292566491`.
- settings: `51f5bee5eab4ae1202fe5dbd813e3d22de43389bf228f71a85d51f748c1f3bac`.

Read-only SQLite `mode=ro` + `query_only=ON`: integrity ok / FK0;
Course8 published, Course10 unpublished, Course10 policy enabled/issuer_approved false.
Первый policy SELECT использовал неверное имя таблицы; после проверки модели повторён
к `certificates_coursecertificatepolicy`. Записей/learner records запросы не меняли/не читали.

## Классификация

M — tracked modified, U — untracked. A/B/C — proposed commits; D optional; E excluded.
Каждая строка A/B/C просмотрена; это не разрешение staging. Никакого broad wildcard.

## Group A — F0 source/regression: 21 (13 M +8 U)

| Статус | Точный путь | Назначение / необходимость | Private/env / overlap |
|---|---|---|---|
| M | `frontend/src/App.jsx` | Routes Forgot/Reset и auth layout | Нет реальных secrets/records; synthetic fixtures где нужны; unrelated hunks не обнаружены |
| M | `frontend/src/api.js` | Anonymous recovery, generation check | Нет реальных secrets/records; synthetic fixtures где нужны; unrelated hunks не обнаружены |
| M | `frontend/src/components/AuthLayout.css` | Recovery layout/status styles | Нет реальных secrets/records; synthetic fixtures где нужны; unrelated hunks не обнаружены |
| M | `frontend/src/components/CourseCurriculum.css` | Locked link hover/focus | Нет реальных secrets/records; synthetic fixtures где нужны; unrelated hunks не обнаружены |
| M | `frontend/src/components/CourseCurriculum.jsx` | Safe login return / existing access panel | Нет реальных secrets/records; synthetic fixtures где нужны; unrelated hunks не обнаружены |
| M | `frontend/src/components/CourseEnrollment.jsx` | Enrollment login return | Нет реальных secrets/records; synthetic fixtures где нужны; unrelated hunks не обнаружены |
| M | `frontend/src/i18n/locales/en.json` | 25 новых EN ключей, старые значения сохранены | Нет реальных secrets/records; synthetic fixtures где нужны; unrelated hunks не обнаружены |
| M | `frontend/src/i18n/locales/kk.json` | 25 новых KK ключей, старые значения сохранены | Нет реальных secrets/records; synthetic fixtures где нужны; unrelated hunks не обнаружены |
| M | `frontend/src/i18n/locales/ru.json` | 25 новых RU ключей, старые значения сохранены | Нет реальных secrets/records; synthetic fixtures где нужны; unrelated hunks не обнаружены |
| M | `frontend/src/pages/CourseDetail.jsx` | Course scope / focus target | Нет реальных secrets/records; synthetic fixtures где нужны; unrelated hunks не обнаружены |
| M | `frontend/src/pages/Login.jsx` | Safe returnTo / recovery entry | Нет реальных secrets/records; synthetic fixtures где нужны; unrelated hunks не обнаружены |
| M | `frontend/tests/course-detail.test.mjs` | Navigation/focus/i18n regression | Нет реальных secrets/records; synthetic fixtures где нужны; unrelated hunks не обнаружены |
| M | `users/urls.py` | Recovery request/confirm routes | Нет реальных secrets/records; synthetic fixtures где нужны; unrelated hunks не обнаружены |
| U | `courses/test_f0_access.py` | Synthetic access regressions | Нет реальных secrets/records; synthetic fixtures где нужны; unrelated hunks не обнаружены |
| U | `frontend/src/pages/ForgotPassword.jsx` | Recovery request UI | Нет реальных secrets/records; synthetic fixtures где нужны; unrelated hunks не обнаружены |
| U | `frontend/src/pages/ResetPassword.jsx` | Fragment removal/reset UI | Нет реальных secrets/records; synthetic fixtures где нужны; unrelated hunks не обнаружены |
| U | `frontend/src/utils/authNavigation.js` | Internal return allowlist | Нет реальных secrets/records; synthetic fixtures где нужны; unrelated hunks не обнаружены |
| U | `frontend/src/utils/passwordRecovery.js` | Pending/cancel/parser helpers | Нет реальных secrets/records; synthetic fixtures где нужны; unrelated hunks не обнаружены |
| U | `frontend/tests/password-recovery.test.mjs` | Synthetic recovery regressions | Нет реальных secrets/records; synthetic fixtures где нужны; unrelated hunks не обнаружены |
| U | `users/password_reset.py` | Token/CAS/limits/origin/async delivery | Нет реальных secrets/records; synthetic fixtures где нужны; unrelated hunks не обнаружены |
| U | `users/test_password_reset.py` | Synthetic security/queue/token regressions | Нет реальных secrets/records; synthetic fixtures где нужны; unrelated hunks не обнаружены |

Новых migrations/dependencies нет. Imports Forgot/Reset, authNavigation,
passwordRecovery, users.password_reset включены в A; остальные зависимости существуют.
Settings excluded. Existing API/auth/access rules сохраняются.

## Group B — F0 documentation: 1 U

| Статус | Путь | Назначение | Private/env / overlap |
|---|---|---|---|
| U | `docs/ux/F0_VICE_RECTOR_FEEDBACK.md` | F0 decisions, historical tests/browser results и ограничения | Без secrets; localhost/tmp references — исторический QA context, не production settings |

Отчёт ссылается на optional D evidence. Если D не включён, screenshot links не будут
самодостаточны после clone. Перед checkpoint явно разрешить D отдельно либо принять
документированную неполноту evidence. Старые test команды зависят от исчезнувшего
`test_settings` в /tmp; для повтора заново задать isolated DB/media, не working SQLite.

## Group C — architecture / living memory: 12 paths

| Статус | Путь | Назначение | Private/env / overlap |
|---|---|---|---|
| U | `docs/architecture/A0_AI_COURSES_2_ARCHITECTURE.md` | Approved baseline, existing vs planned | Без private data; source references/планы, не runtime settings |
| U | `docs/architecture/AGENT_CORE.md` | Future Core/worker boundaries | Без private data; source references/планы, не runtime settings |
| U | `docs/architecture/LEARNING_PROTOCOL_V1.md` | Proposed protocol и minimal A3/A8 | Без private data; source references/планы, не runtime settings |
| U | `docs/architecture/AI_THREAT_MODEL.md` | Security/ACL/privacy/cost gates | Без private data; source references/планы, не runtime settings |
| U | `docs/architecture/A1_1_FEASIBILITY_PLAN.md` | Synthetic live proof proposal, not executed | Без private data; source references/планы, не runtime settings |
| U | `docs/architecture/A1_0_CHECKPOINT_PLAN.md` | Exact checkpoint/preservation report | Без private data; source references/планы, не runtime settings |
| M | `docs/project-memory/CURRENT_STATE.md` | A1.0 и сохранённые F0 additions | F0 + A1.0 additions; осознанно целиком в C, не дублировать в B |
| M | `docs/project-memory/ROADMAP.md` | A1 gates / A0–A10 и сохранённая F-фаза | F0 + A1.0 additions; осознанно целиком в C, не дублировать в B |
| M | `docs/project-memory/ARCHITECTURE.md` | Verified provider/production/design drift | Без private data; source references/планы, не runtime settings |
| M | `docs/project-memory/AI_INTEGRATIONS.md` | Current Groq Guide vs proposed agents | Без private data; source references/планы, не runtime settings |
| M | `docs/project-memory/PROJECT_OVERVIEW.md` | Current checkpoint/source vs dated snapshots | Без private data; source references/планы, не runtime settings |
| M | `docs/project-memory/DECISIONS.md` | Approved A0 direction / future approval boundaries | Без private data; source references/планы, не runtime settings |

CURRENT_STATE/ROADMAP содержат прежние F0 и новые A1.0 hunks; они сохраняются вместе
в C. Это известное пересечение docs phases, не mixed application changes.
Root AGENTS/DESIGN/sidecar и исторические audits/reports не меняются.

## Group D — optional F0 evidence: 16 U (~3.08 MB)

Native security reviewer проверил JSON/PNG: synthetic content, без credentials,
PNG metadata пустые, targeted JSON scan без secret matches. Это bounded review.
Evidence не является functional dependency; отдельно разрешать включение.

| Статус | Путь | Назначение / риск |
|---|---|---|
| U | `docs/ux/evidence/f0/README.md` | Synthetic F0 QA evidence, optional; test context, не private production data |
| U | `docs/ux/evidence/f0/catalog-one-1440.png` | Synthetic F0 QA evidence, optional; test context, не private production data |
| U | `docs/ux/evidence/f0/course-320-kk-dark-text200.png` | Synthetic F0 QA evidence, optional; test context, не private production data |
| U | `docs/ux/evidence/f0/course-320-kk-light-text200.png` | Synthetic F0 QA evidence, optional; test context, не private production data |
| U | `docs/ux/evidence/f0/critical-results.json` | Synthetic F0 QA evidence, optional; test context, не private production data |
| U | `docs/ux/evidence/f0/layouts.json` | Synthetic F0 QA evidence, optional; test context, не private production data |
| U | `docs/ux/evidence/f0/matrix-results.json` | Synthetic F0 QA evidence, optional; test context, не private production data |
| U | `docs/ux/evidence/f0/pending-course-1440.png` | Synthetic F0 QA evidence, optional; test context, не private production data |
| U | `docs/ux/evidence/f0/recover-320-kk-dark-text200.png` | Synthetic F0 QA evidence, optional; test context, не private production data |
| U | `docs/ux/evidence/f0/recover-320-kk-light-text200.png` | Synthetic F0 QA evidence, optional; test context, не private production data |
| U | `docs/ux/evidence/f0/recovery-confirmation-1440.png` | Synthetic F0 QA evidence, optional; test context, не private production data |
| U | `docs/ux/evidence/f0/reduced-results.json` | Synthetic F0 QA evidence, optional; test context, не private production data |
| U | `docs/ux/evidence/f0/reset-320-kk-dark-text200.png` | Synthetic F0 QA evidence, optional; test context, не private production data |
| U | `docs/ux/evidence/f0/reset-320-kk-light-text200.png` | Synthetic F0 QA evidence, optional; test context, не private production data |
| U | `docs/ux/evidence/f0/reset-complete-1440.png` | Synthetic F0 QA evidence, optional; test context, не private production data |
| U | `docs/ux/evidence/f0/reset-validation-1440.png` | Synthetic F0 QA evidence, optional; test context, не private production data |

## Group E — остальные исходные Git status entries: excluded

Точная grouped-инвентаризация остальных исходных entries, не разрешение удалять.
Ignored `.env`, SQLite/backups, protected media, venv/node_modules/caches excluded
даже если не видны Git. Неизвестные production sources сохраняются для owner review.

| Исходный статус | Путь | Причина исключения / риск |
|---|---|---|
| M | `config/settings.py` | Local settings; potential secrets/env, не stage |
| ?? | `.agents/` | Не F0/A1.0; unknown/local purpose, сохранить без включения |
| ?? | `.local-cinematic-qa/` | QA/cache/backup, возможны private/env artifacts |
| ?? | `.local-d73-qa-20261203/` | QA/cache/backup, возможны private/env artifacts |
| ?? | `.local-d74-qa-20261203/` | QA/cache/backup, возможны private/env artifacts |
| ?? | `.local-d75-qa-20261204/` | QA/cache/backup, возможны private/env artifacts |
| ?? | `.local-d80-qa-20261204/` | QA/cache/backup, возможны private/env artifacts |
| ?? | `.local-d81-qa-20261207/` | QA/cache/backup, возможны private/env artifacts |
| ?? | `.local-d82-qa-20261207/` | QA/cache/backup, возможны private/env artifacts |
| ?? | `.local-d83-qa-20261208/` | QA/cache/backup, возможны private/env artifacts |
| ?? | `.local-d84-qa-20261208/` | QA/cache/backup, возможны private/env artifacts |
| ?? | `.local-d85-qa-20261209/` | QA/cache/backup, возможны private/env artifacts |
| ?? | `.local-video-test/` | QA/cache/backup, возможны private/env artifacts |
| ?? | `.vite/` | QA/cache/backup, возможны private/env artifacts |
| ?? | `backups/` | QA/cache/backup, возможны private/env artifacts |
| ?? | `course_assets/module_4/m4-audio-production.json` | Production source/candidate/media/dependency, не F0/A1.0 |
| ?? | `course_assets/module_4/m4-l1-f1-natural-narration.mp3` | Production source/candidate/media/dependency, не F0/A1.0 |
| ?? | `course_assets/module_4/m4-l1-f1-synthetic-narration.wav` | Production source/candidate/media/dependency, не F0/A1.0 |
| ?? | `course_assets/module_4/m4-l12-ru-roman-room-after-v2.wav` | Production source/candidate/media/dependency, не F0/A1.0 |
| ?? | `course_assets/module_4/m4-l12-ru-roman-room-before-v2.wav` | Production source/candidate/media/dependency, не F0/A1.0 |
| ?? | `course_assets/module_4/m4-l2-f1-corrected-transcript.txt` | Production source/candidate/media/dependency, не F0/A1.0 |
| ?? | `course_assets/module_4/m4-l2-f1-speech.wav` | Production source/candidate/media/dependency, не F0/A1.0 |
| ?? | `course_assets/module_4/m4-l2-f1-synchronized.srt` | Production source/candidate/media/dependency, не F0/A1.0 |
| ?? | `course_assets/module_4/m4-l3-f1-clean-reference.wav` | Production source/candidate/media/dependency, не F0/A1.0 |
| ?? | `course_assets/module_4/m4-l3-f1-original.wav` | Production source/candidate/media/dependency, не F0/A1.0 |
| ?? | `course_assets/module_4/m4-l3-f1-processed.wav` | Production source/candidate/media/dependency, не F0/A1.0 |
| ?? | `course_assets/module_4/m4-room-noise-v2.json` | Production source/candidate/media/dependency, не F0/A1.0 |
| ?? | `course_assets/module_4/voice_candidates/README.md` | Production source/candidate/media/dependency, не F0/A1.0 |
| ?? | `course_assets/module_4/voice_candidates/evaluation.json` | Production source/candidate/media/dependency, не F0/A1.0 |
| ?? | `course_assets/module_4/voice_candidates/generate_candidates.py` | Production source/candidate/media/dependency, не F0/A1.0 |
| ?? | `course_assets/module_4/voice_candidates/lesson12-self-contained-dsp/` | Production source/candidate/media/dependency, не F0/A1.0 |
| ?? | `course_assets/module_4/voice_candidates/prepare_filter_v3.py` | Production source/candidate/media/dependency, не F0/A1.0 |
| ?? | `course_assets/module_4/voice_candidates/prepare_room_noise_v2.py` | Production source/candidate/media/dependency, не F0/A1.0 |
| ?? | `course_assets/module_4/voice_candidates/prepare_self_contained_dsp.py` | Production source/candidate/media/dependency, не F0/A1.0 |
| ?? | `course_assets/module_4/voice_candidates/requirements-evaluation.txt` | Production source/candidate/media/dependency, не F0/A1.0 |
| ?? | `course_assets/module_4/voice_candidates/ru_roman_refined/` | Production source/candidate/media/dependency, не F0/A1.0 |
| ?? | `course_assets/module_4/voice_candidates/test_candidates.py` | Production source/candidate/media/dependency, не F0/A1.0 |
| ?? | `course_assets/module_4/voice_candidates/test_filter_v3.py` | Production source/candidate/media/dependency, не F0/A1.0 |
| ?? | `course_assets/module_4/voice_candidates/test_roman_module4.py` | Production source/candidate/media/dependency, не F0/A1.0 |
| ?? | `course_assets/module_4/voice_candidates/test_room_noise_v2.py` | Production source/candidate/media/dependency, не F0/A1.0 |
| ?? | `course_assets/module_4/voice_candidates/test_self_contained_dsp.py` | Production source/candidate/media/dependency, не F0/A1.0 |
| ?? | `course_assets/module_4/voice_candidates/v5_cis_base_nostress-ru_marat.wav` | Production source/candidate/media/dependency, не F0/A1.0 |
| ?? | `course_assets/module_4/voice_candidates/v5_cis_base_nostress-ru_roman.wav` | Production source/candidate/media/dependency, не F0/A1.0 |
| ?? | `course_assets/module_4/voice_candidates/v5_cis_base_nostress-ru_zhadyra.wav` | Production source/candidate/media/dependency, не F0/A1.0 |
| ?? | `course_assets/module_5/m5-l13-v1-production/narration-preview.wav` | Production source/candidate/media/dependency, не F0/A1.0 |
| ?? | `courses/test_module4_audio.py` | Другая media/Studio работа, отдельный owner review |
| ?? | `docs/courses/media-module-4-legacy-assets.json` | Другая media/Studio работа, отдельный owner review |
| ?? | `docs/courses/module-4-audio-demonstrations.md` | Другая media/Studio работа, отдельный owner review |
| ?? | `docs/courses/module-4-cleanup-inventory.json` | Другая media/Studio работа, отдельный owner review |
| ?? | `docs/courses/module-4-elevenlabs-provenance.json` | Другая media/Studio работа, отдельный owner review |
| ?? | `docs/courses/module-4-rnnoise-COPYING.txt` | Другая media/Studio работа, отдельный owner review |
| ?? | `docs/courses/module-4-rnnoise-license-audit.json` | Другая media/Studio работа, отдельный owner review |
| ?? | `docs/design/screenshots/d3/` | Историческое D evidence, не F0 |
| ?? | `docs/design/screenshots/d31/` | Историческое D evidence, не F0 |
| ?? | `docs/design/screenshots/d32/` | Историческое D evidence, не F0 |
| ?? | `docs/design/screenshots/d33/` | Историческое D evidence, не F0 |
| ?? | `docs/design/screenshots/d4/` | Историческое D evidence, не F0 |
| ?? | `docs/design/screenshots/d66/` | Историческое D evidence, не F0 |
| ?? | `docs/design/screenshots/d80/` | Историческое D evidence, не F0 |
| ?? | `docs/design/screenshots/d81/` | Историческое D evidence, не F0 |
| ?? | `docs/design/screenshots/d82/` | Историческое D evidence, не F0 |
| ?? | `docs/design/screenshots/d83/` | Историческое D evidence, не F0 |
| ?? | `docs/design/screenshots/d84/` | Историческое D evidence, не F0 |
| ?? | `docs/design/screenshots/d85/` | Историческое D evidence, не F0 |
| ?? | `docs/instructor-studio/e2e-101848f-real-api.md` | Другая media/Studio работа, отдельный owner review |
| ?? | `docs/instructor-studio/e2e-c7f9aa7-real-api.md` | Другая media/Studio работа, отдельный owner review |
| ?? | `docs/instructor-studio/evidence/` | Другая media/Studio работа, отдельный owner review |
| ?? | `e modules 2-4 and inline learning media"` | Не F0/A1.0; unknown/local purpose, сохранить без включения |
| ?? | `frontend/tests/browser/microinteractions-runtime.mjs` | Старый optional D browser helper, не F0 source dependency |
| ?? | `frontend/tests/browser/reflow-accessibility-runtime.mjs` | Старый optional D browser helper, не F0 source dependency |
| ?? | `frontend/tests/browser/studio-assessment-runtime.mjs` | Старый optional D browser helper, не F0 source dependency |
| ?? | `frontend/tests/browser/studio-dashboard-runtime.mjs` | Старый optional D browser helper, не F0 source dependency |
| ?? | `frontend/tests/browser/studio-integrated-runtime.mjs` | Старый optional D browser helper, не F0 source dependency |
| ?? | `frontend/tests/browser/studio-publication-runtime.mjs` | Старый optional D browser helper, не F0 source dependency |
| ?? | `scripts/generate_module_4_audio.py` | Другая media/Studio работа, отдельный owner review |
| ?? | `skills-lock.json` | Не F0/A1.0; unknown/local purpose, сохранить без включения |
| ?? | `video-production/lesson-114-production/node_modules` | Production source/candidate/media/dependency, не F0/A1.0 |
| ?? | `video-production/lesson-114-production/out/` | Production source/candidate/media/dependency, не F0/A1.0 |
| ?? | `video-production/lesson-114-production/public/f1-speech.wav` | Production source/candidate/media/dependency, не F0/A1.0 |
| ?? | `video-production/lesson-115-production/audio/music/` | Production source/candidate/media/dependency, не F0/A1.0 |
| ?? | `video-production/lesson-115-production/audio/narration/` | Production source/candidate/media/dependency, не F0/A1.0 |
| ?? | `video-production/lesson-115-production/audio/narration_sentences/` | Production source/candidate/media/dependency, не F0/A1.0 |
| ?? | `video-production/lesson-115-production/node_modules` | Production source/candidate/media/dependency, не F0/A1.0 |

## Proposed local commits — НЕ выполнены

1. A21: `feat: add safe password recovery and course access navigation`.
2. B1: `docs: record F0 UX verification and delivery limitations`.
3. C12: `docs: establish AI Courses 2.0 architecture baseline`.

Перед каждым — новая сверка branch/HEAD/index/path/hashes; только exact `git add --`
для перечисленных путей. Не `add .`, `-A`, `-u`; не D/E автоматически. Затем cached
name-status/stat/full diff/check и targeted secret review. Новые hunks требуют
переклассификации. Если owner authorizes snapshot commits, брать именно reviewed bytes.
A1.0 не разрешает staging/commit. Нужен актуальный verified recovery backup
source+DB+media, если прежние backups не покрывают F0/A1.0.

## Review / ограничения

Независимый native `security_reviewer`: read-only F0 source/evidence review;
21-file scope, imports complete, mixed app hunks/secrets не обнаружены. Ни tests,
ни browser этим reviewer не запускались. Queue/shared limiter/SMTP и старые JWT —
отдельные F6 вопросы. Source checkpoint не означает production recovery acceptance.

[A1.1 proposal](A1_1_FEASIBILITY_PLAN.md) требует отдельного approval. В A1.0 нет
model API calls, новых dependencies или migrations. Исторические frontend655 /
Django91 — результаты F0, не новый запуск. Validation A1.0 фиксируется ниже.

## Финальная верификация A1.0

- 11843 исходных path entries сверены повторно: отсутствующих 0, неожиданных
  изменений 0. Из existing изменились только 6 разрешённых project-memory страниц;
  добавились ровно 6 architecture Markdown. Все F0 application/test/report/evidence
  bytes, остальные Git-visible файлы и 115 media path entries сохранены.
- SQLite/settings SHA-256 совпали с before-state; повторный read-only integrity ok,
  FK0, Course8 published, Course10 unpublished, его policy/issuer approval false.
- Branch/HEAD прежние; index побайтно совпал с исходным и остаётся пустым;
  non-Codex refs, включая master/release, не изменились. Infrastructure capture refs
  не являются пользовательскими commits и не удаляются/не нормализуются.
- `git diff --check` и `git diff --cached --check` — PASS. Для новых untracked docs
  отдельно проверены trailing whitespace и EOF; Markdown local links:63/63,
  inline source path references:56/56 существуют. RU/KK/EN existing JSON parse:3/3.
- Итоговый status: 20 modified tracked, 92 grouped untracked entries. Рост относительно
  старта: ещё 4 memory страницы стали modified и новая directory `docs/architecture/`;
  прежние CURRENT_STATE/ROADMAP были modified уже до A1.0. Ничего не staged.
- Новый frontend/backend suite, browser QA и live inference не запускались:
  изменения только документационные, application bytes проверены unchanged.
  Отдельный native security reviewer сделал read-only scope/evidence review.

Verification details локально: `/tmp/ai-a10-baseline-_8q9p_3p/verification.json`.
Ограничение: baseline не архивирует ignored дерево целиком, не заменяет backup,
не доказывает production deployment/SMTP/provider availability. Старые временные
QA environments не считаются воспроизводимым test runner. F1 не возобновлялся.
