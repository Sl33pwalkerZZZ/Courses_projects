# Architectural and Project Decisions

## 2026-12-22 — source release, mutable evidence и MOCK

Source checkpoint содержит минимальные synthetic legacy fixtures и repo-native
MOCK launcher; operational ledger/lock, raw traces и QA environments не публикуются.
Отсутствующий ledger в clone не даёт нового live allowance:9/9 уже исчерпаны.
Обычный run.sh не выполняет миграции/worker; безопасная демонстрация использует
только проверенный внешний root, отдельный secret, real worker с injected mock.
Remote master имеет собственный merge commit: сохранять обе истории будущим reviewed
PR/merge, не переписывать master. npm audit требует отдельного triage до production.


## 2026-12-22 — A1 isolation, uncertainty and worker decisions

- Protected working settings не редактируются: explicit external-root app/URL overlay,
  reusable QA settings с locmem email/cache и live OFF; no production activation.
- Unknown HTTP403 usage нельзя refund/обнулить: legacy owner recovery exact pinned
  historical bytes, full ceiling debit, no arbitrary JSON attestation. Новые ошибки
  остаются pending с direct request-bound receipt. Cumulative request limit9 исчерпан.
- SQLite pilot single flock worker, short write transactions/CAS90sec lease/60sec run;
  stale/uncertain running fails, не auto-retry. Нельзя обещать exactly-once external billing.
- Два профиля делят bounded core; only3 registered read tools, existing lesson ACL,
  current actor own enrollment context, no grading/mutations/quiz answer exports.
- Owner-only raw goals/results, event name/count/usage-only caps; ручная retention policy
  до production. Нет скрытого reasoning, unlimited history или fabricated tool timeline.
- Activity session-keyed, independent errors, incremental bounded polling. A2 только proposal.


## 2026-12-02 — D7.2b: operational editor hierarchy без изменения контрактов

- UI уточняется scoped classes поверх существующих CourseWorkspace/metadata/lesson draft hooks; плотный текст/формы остаются на opaque surfaces, navigation/context сохраняют approved glass hierarchy. Selected lesson следует editing state, не новому routing/state model.
- Файлы показывают только API kind/label/filename и существующие placement/pair relations. Размеры, remove/replace и processing states не выдумываются. New source_sections/rename/move semantics не вводятся.
- Editor reflow и общий page overflow учитываются отдельно; shared-footer390RU/200% остаётся явным follow-up. Утраченным screenshot нельзя приписывать доступный before evidence; CSS-disabled comparison помечается реконструкцией. См. D7.2b report.

## 2026-12-02 — D7.1: dashboard actions следуют API и authority

- Dashboard priority queue использует только pending_submissions/pending_publications из существующего scoped API. Publication review action виден только moderator; author count остаётся неинтерактивным ожиданием. Enrollment counts и per-course request status не выдумываются.
- is_published отображается отдельно от публикационной заявки; точное состояние заявки остаётся в Publication. Course rows и операционная иерархия обновляются без вмешательства в editors/dirty guards.
- Synthetic component browser matrix не объявляется authenticated Django E2E. Source/role contract подтверждён отдельно; full integrated acceptance относится к D7.5.
- Доказательства и ограничения: docs/instructor-studio/d7-1-dashboard-ux.md.


## 2026-12-01 — D7.2a: baseline metadata и pending navigation

- Metadata существующего draft используют тот же проверенный S2.1 navigation/beforeunload mechanism с отдельным confirmation key; lesson default остаётся прежним. Не вводим второй router blocker и не меняем BrowserRouter.
- Базовая форма metadata нормализует только представление direction ID; successful response подтверждает submitted snapshot, не newer input. Pending write тоже блокирует уход, даже если поля вернулись к старому baseline: сервер ещё может принять другую версию.
- Draft остаётся в памяти, без browser storage. Abort не является гарантированным undo принятого PATCH. Create/WordImport и quiz/assignment guard остаются отдельными задачами.
- Проверки/границы: docs/instructor-studio/d7-2a-course-metadata-draft.md.


## 2026-12-01 — D6.6: reflow и streaming-fixture lifecycle

- Для200% текста в узком learning workspace сохраняем размеры/содержимое и разрешаем intrinsic flex shrink и перенос только внутри assignment/rubric/completion компонентов. Не используем overflow:hidden как маскировку проблемы и не меняем shared shell.
- Streaming response внутри Django TestCase закрывается штатным test-client iterator lifecycle (либо полным вычитыванием небольшой fixture), не прямым response.close(), вызывающим request_finished внутри atomic. Тест прерванного потока проверен на файловой SQLite; production cleanup/гранты не меняются.
- Исчезнувшие временные E2E артефакты не считаются восстановленными: прошлые подтверждённые результаты явно отделяются от повторённых проверок. Ограниченные не содержащие секретов browser evidence сохраняются в docs/design/screenshots/d66/.
- См. docs/design/D6_INTEGRATED_QA.md. D7/D8 требуют следующей задачи владельца.


## 2026-11-27 — learning-first Profile without coupled resources (D6.5)

- Primary Profile action is an available next lesson from existing enrollment data. Preserve API ordering; without last-visited data, do not claim recency, invent a recommended lesson or reorder courses. Show continuation once prominently without a second progress visualization; enrolled cards retain their own existing actions and one native accessible progress indicator each.
- DOM and visual order agree: account, continuation, navigation, courses, applications/certificates, activity. Keep dense course cards opaque; use established tokens rather than a new dashboard palette or decorative metrics. Activity remains fully available, with its actual dates/statistics and keyboard calendar.
- Profile presentation may be extracted for testing, but account/enrollment loading and contextual retry remain separate resources under the same generation-keyed private subtree. Independent sections do not wait for enrollment success; failed access clears unavailable data and retained network-error data is identified as last-confirmed, including continuation. Certificate rules and backend access remain authoritative.

## 2026-11-27 — conservative assessment presentation (D6.4)

- Treat assignment descriptions as canonical plain text: paragraph boundaries may improve presentation, but retain original separators/textContent and do not infer course-specific headings, requirements or Markdown. Reuse this renderer in student and Studio views.
- Display rubric feedback per submission revision using existing canonical criterion keys/labels and valid integer0–25 values. Show a total only for all four available valid scores; missing/partial values remain unknown. Backend grading remains authoritative.
- Use native details/summary for optional quiz guidance and compact mobile question navigation. Preserve direct access to every question and explicitly restore focus after collapsed-map navigation. No attempt/scoring policy changes or new dependencies.

## 2026-11-27 — independent, session-scoped Profile resources

- Profile account metadata and enrollments are independent resources, each with contextual retry and last-confirmed same-session data. Unknown/error is not an empty course list. Network failure does not unmount unrelated activity, applications or issued certificates. Role-dependent controls require known account metadata; server authorization remains authoritative.
- Profile's complete private subtree is reset by auth generation and removed on logout; resource requests additionally abort and reject stale-generation callbacks. No private Profile cache is persisted across accounts. D6.1 retains the smallest pending-input solution: native disabled fieldset and synchronous request lock, not autosave or changed submission semantics.

## 2026-11-26 — owner-authorized release rotation and production-only beta

- Supersedes the earlier active-key push blocker: remove the exposed signing key from current source, require a private production environment secret and never accept the historic key as fallback. Leave already-public history unchanged. Local development uses a stable private ignored mode600 key; preserve unrelated local settings changes outside the commit. Production entrypoint is config.production, fails closed, disables DEBUG/issuance, isolates private media and uses SMTP.
- One release-branch push is authorized after security review. A revoked key in existing public history alone is not a release blocker. No all-ref/mirror/force push.
- Course10 beta publication is authorized only after actual deployment, private database/media restoration and smoke tests, using existing manual Studio acknowledgements and admin approval. No local SQLite publication and no certificate activation. See deployment handoff for exact gates and known operational limitations.

## 2026-11-26 — bounded Groq guide and release safety gate

- Owner prioritizes the minimal AI Guide and release over D6–D8. Reuse lesson authorization and a database title/text allowlist; never accept client lesson content or query quiz keys/submissions. Each question is a stateless Groq call; chat stays in React state. This is not RAG. Keep RU/KK/EN, omit reasoning, sanitize provider errors and prohibit response caching. The basic 12/min cache throttle is not a distributed cost quota; deployment needs shared cache and provider budget controls.
- `/api/ai-guide/` avoids reserving a valid course slug. The guide needs no sibling lesson key because LessonWorkspace already resets by lesson/session. Identical Guide/Quiz keys caused real duplicate DOM and were fixed before committing.
- Release push authorization depends on whole-history safety. The active tracked Django signing key is already origin-exposed: do not push, rewrite history or change settings silently. Production externalization/rotation needs a separate owner decision, and Groq needs valid backend credentials. Preserve private env files and backups outside Git.

## D5 — discovery and course information hierarchy (2026-11-25)

- Owner approved preserving the landing hero/ASCII while replacing the catalog grid with horizontal discovery cards, an open course title, a separate access panel and a continuous curriculum. Preserve Obsidian/Frost/Aqua, D3.3 materials and D4 behavior; no new dependencies or theme implementation.
- The current public course API has no cover image or distinct learning-outcome fields. Use original, decorative SVG geometry and actual direction/title/description/counts, never invented thumbnails, progress, ratings or publication badges. Keep protected lesson links dependent on confirmed enrollment; instructor drafts still use Studio preview.
- D4 was explicitly accepted and committed as88a9b85. D5 stays uncommitted for owner visual acceptance; D6 and publication/certificate changes require separate tasks. See docs/design/D5_CATALOG_COURSE_REDESIGN.md for exact evidence and limits.

## D4 — state-preserving theme reveal and snapshot lifecycle (2026-11-25)

- Owner authorized D4 separately; preserve D3.3 materials/palette and all application state. ThemeProvider changes context/dataset only; no subtree cloning/remount/routes. Native reveal is runtime-enhancement, not a permission or session change.
- Original48-point contour originates at actual toggle;720msdesktop/560mobile. Unsupported/rejected native snapshot or pseudo-animation uses420ms CSS color fallback +smallripple. Reduced/hidden immediate. Generations invalidate late callbacks; rapid parity retained via requestedTheme ref.
- Explicitly cancel filled WAAPI effect and skip/release native snapshots on completion; finished cleanup is scoped to its own active transition. Preserve focus and live media. Pause liquid physics duringreveal; short blend duringfallback.
- ClosedSQLite test error reproduced only with file-backed TestCase after response.close; request_finished closes atomic connection. AffectedtestalonePASS and standard isolatedmemory36PASS. No production code/settings change to suppress it.
- Native motion reviewer unavailable: nativefrontend reviewer substituted; combined contour/boundary evidence accepted within1000x760login only, not a generalFPS guarantee. Owner hardwarebrowser visual acceptance remains separate.

## D3.3 — selective optics and explicit fallback (2026-11-25)

- Owner confirmed transparent shells/cards/navigation and dense reading/assessment/forms; preserve composition. A workspace38%, B panels48%, C small floating backplate28%, D reading96%. Nested Studio B panels tint one shared A backdrop rather than repeating filters.
- Original deterministic edge-normal PNG + SVG displacement on header pseudo-element only; foreground is outside filter. Chromium desktop enhancement is conditional; Firefox/mobile/reduced use64/68% frosted fallback. No third-party code or dependencies.
- Treat computed CSS as insufficient visual evidence. Chromium production-map pixel A/B confirmed refraction. Native Firefox143 headless SWGL does not demonstrate ordinary blur; document readable tint/edge fallback and require owner hardware-browser review. No sustainedFPS claim from computation microbenchmark.
- Materials report and screenshots are review evidence, not owner approval. D4 starts only after separate owner approval.

## D3.2 — shared authoring shell and bounded visual motion (2026-11-25)

- Keep approved Obsidian/Frost/Aqua. Replace rigid SVG ribbons with original low-resolution Canvas light-field deformation. Continuous effects have hidden/reduced cleanup and explicit lower mobile budget; targetFPS is not measured performance guarantee.
- OpticalCompanion uses pointer geometry only, never typed data. All Studio routes share a wide persistent shell with stable Outlet; no route remount keys added, no editor/API/permission rules changed. Main shell is brought forward from D7; D7 now means remaining refinement/finalverification.
- Distinguish68/72% frosted layering from genuine optical refraction. Owner explicitly plans D3.3 for transparency, edge distortion/specular/material layering with Firefox/performance fallback. Referencefreefrontend fetch403 means no license/code reuse assumed.
- Owner roadmap: D3.2,D3.3,D4–D8,F1metadata,F2certificates,F3Git/integration,F4ownerpublication,F5RAG+LLMtutor,F6production,F7HTTPSlaunch. Tutor may explain/source-ground/formatively guide, never expose assessment keys or replace instructor grades. Additional courses wait until v1.0 launch; infrastructure choices require limits/institutional-use/cost/security/reliability review. These are future stages, not executed decisions/configuration.

## D3.1 owner-directed material and motion (2026-11-25)

- Owner explicitly supersedes Graphite/Lime with Obsidian/Frost/Aqua and controlled Liquid Glass. Existing product truth, all access rules and course state remain fixed. Preserve semantic success/error colors; reader/form controls stay legible and predominantly opaque.
- Original continuously rotating ASCII torus is anchored to hero; one separate bounded passive parallax supplies scroll continuity. SVG currents use transform animation, pause hidden, static reduced-motion fallback; no WebGL/new dependency or borrowed ASCII code.
- Studio overview demonstrates sidebar/metrics hierarchy; deeper authoring and complete D7 redesign remain out of scope. Theme persistence unchanged; D4 transitions require separate approval.

## D3 original ASCII and scoped composition (2026-11-25)

- Reuse D2 typography/palette while replacing the landing topology; preserve separate catalog/card/business contracts for D5. Primary destination is available courses, confirmed by owner; no fabricated platform statistics/reviews or built-in AI generation claims.
- Original seeded glyph geometry, event-driven Canvas, natural passive scrolling, static pre fallback for mobile/reduced-motion/no-canvas. No external ASCII art/code/WebGL packages; React Bits/ascii libraries used as references only after license inspection.
- Normalize IBM Plex Mono OFL text line endings only, preserving wording and upstream license hash alongside normalized local hash; never alter font binaries to resolve whitespace.

## D2 semantic foundation and local typography (2026-11-24)

- Owner-directed Graphite & Lime replaces the mandatory future Amethyst visual direction. Preserve existing --v2-* token compatibility and index aliases while introducing --color-* semantic roles; no wholesale page/layout migration in D2.
- Use self-hosted OFL Noto Sans400–800 plus IBM Plex Mono400. Exact evaluated Manrope file lacks required Kazakh characters; do not rely on per-character system fallback. Keep licenses, source URLs, exact hashes and cmap regression coverage with fonts.
- Lime fill always has dark ink; light links/focus/progress use deep green. Separate decorative and meaningful control borders. No new dependencies, public demo route, business-state changes or new motion loops. Future ASCII/theme transitions remain D3/D4.

## 2026-11-24 — D1 redesign audit and proposed motion scope

- User-approved Graphite & Lime replaces the old mandatory visual direction for future redesign, while product/functionality remains. D1 is analysis/screenshots/documentation only, not implementation of a new visual system.
- D1 recommends one original educational ASCII Scroll scene for homepage, native scroll and static/reduced-motion/mobile fallback; no mandatory3D/slider/demo stack or newdependency. Final tokens/fonts and scene implementation are D2/D3 decisions.
- Detector findings are stylistic candidates, not accessibility or release failures. Source/browser evidence and exact scope are recorded in docs/design/D1_VISUAL_AUDIT.md. No real course publication, Studio attestations, student state or certificate changes.

## 2026-11-24 — Draft-course review unavailability and publication separation

- Reviews API stays published-only. Its404 within a loaded course overview is a neutral unavailable state, never a fabricated empty review list or authority to post.401 and other failures retain login/retry; success clears stale error. No backend access expansion.
- Publication's two content-review acknowledgements remain human decisions, even after automated C1–C5 checks. Certificate activation/issuer/public-origin decisions are independent from publication; preserve disabled issuance and truthful116notice until separately authorized.
- Evidence: docs/courses/course10-publication-c5.md; targeted isolated browser and publication/review/certificate regressions.

## 2026-11-23 — Per-grant protected playback cookie slots

- Native playback uses /lesson-attachments/<attachment>/playback/<grant_pk>/ with a distinct HttpOnly cookie name and exact Path per grant. Numeric PK is a selector, not a capability; signed gid plus server PK/nonce/user/file/access/TTL checks remain mandatory. DELETE clears only its nonce's slot. This prevents obsolete responses overwriting an active grant, including same-attachment tabs.
- Legacy /playback/ remains bounded read-only compatibility for signed payloads withoutgid; no new shared cookies. New/legacy namespaces cannot cross-authorize. New frontend accepts both; an old cached bundle needs refresh when backend/frontend are upgraded together. No schema changes or permission weakening; manual expiry Retry remains.
- Evidence: docs/courses/video-playback-c31.md (41Django/64frontend tests and real isolated Chromium). Working DB/media/settings untouched.

## 2026-11-23 — C2 pinned published-quiz order exception

- Owner-authorized Quiz5 order correction is an explicit operator-only management command, not an expansion of Studio edit permissions. Normal PUT deletes/recreates choices, so it must not be used for ID-preserving reorder.
- Only existing QuizChoice.order may change, with exact pinned IDs/text/keys/links/metadata and a fully before/after permutation. Any attempts before transition require renewed review; later attempts do not prevent a no-write KEEP. No unpublishing, regrading or historical snapshot rewrites. SQLite IMMEDIATE + verified backup + atomic updates preserve scope. Source JSON carries the same future-import ordering.
- Verified only on isolated databases; working apply still requires separate approval. See docs/courses/course10-quiz-order-c2.md.

## 2026-11-16 — Studio drafts and BrowserRouter leave guards

- Workspace resource retention is opt-in, scoped to API path plus auth generation. It must preserve editor subtree during refresh but clear private data on permission/session change. No draft persistence in localStorage.
- A successful save advances only the submitted baseline; newer edits remain dirty. Keep form controls editable during pending saves and preserve keyed lesson identity.
- BrowserRouter requires an early, otherwise inert POP dispatcher before its listener, plus an active Studio editor guard. Late listeners failed in actual Chromium. The implementation uses UNSAFE_NavigationContext/numeric history idx; upgrades require route/Back/reload regression checks. Existing native localized confirm pattern retained; no router migration or API change.


**Evidence review date:** 2026-11-09. This records decisions supported by project instructions, source and audit reports. It is not a reconstruction of undocumented conversations; unknown rationale is labeled.

## D-01 — Preserve Course 10 as the single media-course curriculum; do not publish by default

- **Decision:** Add Modules 1–5 inside existing Course 10 (`ai-media-content`); keep it unpublished until the owner explicitly approves publication.
- **Context:** The database audit mapped five modules and 15 lessons, with Lessons 113–115 in Module 5.
- **Reason:** Course 10 is the existing canonical course; separate QA courses are technical fixtures, not curriculum.
- **Consequences:** No duplicate Course 10 or Module 5 course should be created. Lesson 115 and Module 6 remain open work.
- **Evidence:** `docs/project-audit/02-course-content-and-database-audit.md`; `AGENTS.md` audit boundaries.

## D-02 — Graded assessment is reserved for Module 6, whose specification is not yet defined

- **Decision:** Modules 1–5 learning activities remain optional/ungraded; do not invent Module 6 structure, grading or certificate requirements.
- **Context:** Module 5 lesson sources reserve graded assessment for Module 6, but the audited project contains no Module 6 content or rubric.
- **Reason:** Assessment structure and learning outcomes are author decisions.
- **Consequences:** Obtain approved lesson count/topics, learning objectives, quiz/assignment criteria, review/retake policy and completion evidence before authoring.
- **Evidence:** Course audit section “Module 6 — UNKNOWN”; Course 10 JSON and asset sources listed there.

## D-03 — Course material has canonical sources; importers must not silently overwrite conflicts

- **Decision:** Use course-specific source documents/JSON plus explicit approved update records; retain conflict/fingerprint checks. Do not bulk-reimport a course to apply an editorial correction.
- **Context:** Audit found approved Lesson 92 data differing from the base Course 8 JSON and multiple historical manifests with stale status.
- **Reason:** Preserve reviewed material, IDs, student progress and media associations.
- **Consequences:** Make narrow idempotent updates only with explicit approval; mark historical/planning/completed manifests and reconcile source snapshots deliberately.
- **Evidence:** `docs/project-audit/02-course-content-and-database-audit.md`, source-of-truth section.

## D-04 — Protected lesson media remains behind authenticated access

- **Decision:** Lesson images/audio/downloads/video use private protected storage and server-side lesson authorization. Native video uses scoped short-lived grants/cookies and range delivery rather than permanent JWT query strings or public URLs.
- **Context:** Browser media elements cannot attach the application's Authorization header.
- **Reason:** Preserve enrollment, instructor-preview and revocation checks for media bytes.
- **Consequences:** Production must provide same-origin HTTPS/proxy routing for the playback cookie. Do not move lesson files into a public static/media handler.
- **Evidence:** `docs/protected-lesson-video.md`, `courses/video.py`, `courses/media.py`, Technical Audit 01 and 04.

## D-05 — Lesson, quiz and assignment evidence are separate

- **Decision:** Lesson completion, quiz attempts and assignment review remain separate records and semantics. Certificate eligibility is calculated server-side from configured evidence.
- **Context:** Platform supports independent progress and assessments; assignment approval must be attributable.
- **Reason:** A quiz attempt or lesson check-off alone must not falsely imply all course requirements were satisfied.
- **Consequences:** Do not merge these APIs or award certificates from client-submitted claims.
- **Evidence:** Course audit assessment/completion section; `quizzes/README.md`; certificate eligibility service mapping.

## D-06 — Keep inference-provider claims separate from educational subject matter

- **Decision:** Do not claim that the learner platform uses a model provider unless a runtime integration exists in source. Silero TTS is course-asset production, not app inference.
- **Context:** Bounded application scan found no hosted/local model client; AI tools appear in lesson data.
- **Reason:** Avoid overstating product capabilities and confusing content with application behavior.
- **Consequences:** Document future provider integrations and data boundaries if introduced.
- **Evidence:** Technical Audit 01, AI section; [AI_INTEGRATIONS.md](AI_INTEGRATIONS.md).

## D-07 — Treat Git worktree and local media as user-owned state

- **Decision:** Preserve uncommitted/untracked work; do not stage broad directories, clean files, or assume local media is disposable. Keep local config/database/backups out of Git.
- **Context:** The worktree has intentional `config/settings.py` changes, many untracked production assets, local QA outputs and imported skill material.
- **Reason:** Some files are production source or rollback assets; others are local-only, and their status cannot be inferred safely from being untracked.
- **Consequences:** Review explicit paths and staged diff before any commit; maintain separate verified backups for database and media.
- **Evidence:** current `git status` at 2026-11-09; `docs/project-audit/03-media-and-production-audit.md`; `docs/git-checkpoint-readiness.md` if present.

## D-08 — Do not rerun demo seeding as a harmless refresh

- **Decision:** Inspect the effects before running `seed_demo_courses`.
- **Context:** Audit found it uses `update_or_create` and forces `is_published=True`, while the audited demo courses were unpublished.
- **Reason:** A rerun can change visibility, not merely insert missing content.
- **Consequences:** Add protections only in a separately scoped implementation task; do not run against persistent data casually.
- **Evidence:** Course audit source-of-truth section.

## D-09 — Separate fast checks from local-media-heavy tests

- **Decision:** Consider isolating source-backed large media/integration tests from the default Django suite, without weakening coverage.
- **Context:** The full Django suite did not finish in Audit 04; optional Lesson 113/114 tests may read large local assets.
- **Reason:** Make CI/test feedback bounded and reproducible.
- **Consequences:** Any test reorganization must preserve a documented integration-media verification path.
- **Evidence:** Technical Audit 04 testing and remediation sections. This is a recommendation, not an implemented decision.

## D-10 — Lesson 115 production may use Remotion explanatory illustrations

- **Decision:** Continue the existing Remotion/FFmpeg pipeline for Lesson 115 instructional motion graphics and narration; a CapCut/OBS recording setup is not required to produce these explanatory demonstrations. Any editor-like schematic must be technically accurate and clearly labeled as an illustration, never represented as genuine CapCut footage. Keep generated media local and unattached until separately reviewed and integrated.
- **Context:** The owner explicitly directed continuation of the existing Remotion workflow, identified CapCut as lesson subject matter rather than a production dependency, and required truthful disclosure of software-interface illustrations.
- **Reason:** Produce the lesson with the established reproducible toolchain without fabricating screen recordings or blocking on unavailable capture tools.
- **Consequences:** V1's technical master remains pending human listening and author approval. V2/V3 require independent preview and QA. Course 10 remains unpublished; no database or attachment update follows automatically.
- **Evidence:** `video-production/lesson-115-production/V1_PRODUCTION_QA.md`; current Lesson 115 production task instructions.

## D-11 — Certificate lesson completion can use an explicit policy scope

- **Decision:** A nonempty `CourseCertificatePolicy.required_lessons` relation is the exact set used for certificate lesson-completion eligibility. If the relation is empty, `require_all_lessons=True` preserves the legacy all-course-lessons behavior. A nonempty scope takes precedence over that fallback flag.
- **Context:** The approved Course 10 certificate requirements cover the 15 instructional lessons in Modules 1–5 and exclude the Module 6 assessment lesson, while Course 8 must continue requiring every course lesson.
- **Reason:** Reuse the existing policy and server-side eligibility service while making the lesson scope explicit and testable.
- **Consequences:** The policy form validates selected lessons against its course; eligibility fails closed for invalid cross-course scope data. Migration `certificates.0005_coursecertificatepolicy_required_lessons` is additive and remains unapplied to the working database pending the separately approved migration workflow. This decision does not create or configure a Course 10 policy or authorize Module 6 records.
- **Evidence:** `certificates/models.py`, `certificates/services.py`, migration `certificates/migrations/0005_coursecertificatepolicy_required_lessons.py`, and isolated eligibility tests.

## D-12 — Certificate names require learner confirmation separate from profile data

- **Decision:** A certificate snapshot can use only the learner-owned, NFC-normalized `certificate_name` when a server-side confirmation timestamp applies to that exact value. Saving and confirming are separate actions; changing the name clears confirmation.
- **Context:** Course 10 requires an explicit learner-controlled certificate display name while administrative issuance must not override it.
- **Consequences:** Eligibility includes the confirmation requirement, issuance locks and rereads the student row, and certificate snapshots remain immutable after later name changes. The endpoint has no student identifier and is limited to the authenticated `student` role. Migration `users.0002_user_certificate_name_and_more` remains pending on the working SQLite database.
- **Evidence:** `users/models.py`, `certificates/services.py`, `certificates/views.py`, `certificates/admin.py`, and isolated certificate tests.

## P1G — Existing issued snapshots remain privately readable when issuance is disabled (2026-11-13)

Owner-authorized separation: the authenticated own certificate list and previously authorized PDF download do not depend on CERTIFICATES_ENABLED. They read stored snapshots without recalculating eligibility, changing name confirmation or issuing records. Ownership, revocation/evidence, trusted PDF origin and private/no-store remain required. No separate certificate detail route is introduced.

Public verification and course eligibility/status retain the global gate. Issuance/revocation services and disabled-mode Admin policy writes/issue/revoke remain blocked; Admin reads remain visible to authorized staff. Certificate-name confirmation stays independently student-owned as before. A downloaded PDF's verification link is intentionally unavailable while public verification is gated. Any future public-read expansion or trusted-origin/global enablement requires its own authorization. Evidence: `docs/courses/certificates-read-only-p1g.md` and isolated certificate regression tests. This supersedes historical documentation permitting Admin policy preconfiguration/revocation while the global feature is disabled.

## P1I — Optional public verification does not block authenticated PDF reads (2026-11-13)

Owner-approved: an issued valid snapshot can render as an authenticated private PDF without CERTIFICATE_PUBLIC_ORIGIN. The renderer omits QR/link if public verification is disabled or explicit origin is absent/invalid; it never uses request Host. Existing public verification route and issuance gate remain unchanged. Same API supports inline preview and attachment download, with identical snapshot metadata and no record mutation. Profile hides unavailable public verification and keeps preview Blob URLs session-scoped. This supersedes only P1G's origin-as-download-prerequisite; it does not authorize public verification or issuance. Evidence: `docs/courses/certificate-pdf-p1i.md`.


## 2026-11-16 — Studio section renaming preserves title anchors atomically

Existing source_sections are title strings, not synthetic immutable IDs. S3 uses explicit expected-old/new intents on the existing owned unpublished lesson PATCH. Validate unique body headings/ordered source titles and reject collisions; save text, image-placement references and all matching attachment anchors in one transaction. Move video/VTT together by their existing shared anchor, retaining IDs/files; never infer pairing from filenames or repair existing orphan anchors. Refresh lesson state after obtaining the course lock. Editor-only invalid inputs remain dirty; save acknowledgements rebase newer intents. Any stale-prop display alias must be scoped to attachment ID and expected old anchor, never historical title alone (freed titles can be reused). See `docs/instructor-studio/s3-section-renaming.md`. No schema change, public-media change or live-data update.


## 2026-11-16 — Studio S4.1 moves preserve implicit video/WebVTT groups

Keep the existing title-anchor pairing contract until an explicit video/track relation is separately designed. The owned unpublished lesson placement PATCH accepts expected saved headings/source/subtitle ID, moves a uniquely linked video/VTT together atomically and rejects conflicting destination video/VTT. Direct VTT moves are deferred; audio/SRT stay independent. Only expose inline targets accepted by the student section resolver. Pending local title renames and active lesson saves block movement; media refresh must retain dirty lesson fields. Attachment IDs/files/order and private delivery remain unchanged. See `docs/instructor-studio/s4-1-attachment-placement.md`.


## 2026-11-18 — Studio final assignments reuse the existing contract

S5.1 supports existing final_media_project in the Studio selector and assignment serializer, with text/file submission types. The model has no title field: use description for the full assignment name+instructions without inventing a new persisted title or rewriting content. A shared safe-text component preserves line breaks in Studio/student instruction previews. Existing four review criteria remain fixed at integer0–25 and are displayed read-only; rubric configuration, quiz editing and certificate rules are separate work. Existing-submission and published-content locks remain authoritative. See docs/instructor-studio/s5-1-assignment-authoring.md.


## Studio section creation uses existing title anchors (2026-11-18)

Creation appends source_sections and exact standalone heading paragraphs in text_content through the existing lesson PATCH, without another section model or API field. First-section creation explicitly places a chosen heading before existing plain text, preserving that text inside the section to satisfy the current renderer's first-heading rule. Legacy teaching-block/identifier lessons retain their existing editor until an explicit conversion workflow exists. New anchor validation protects orphan media from accidental reassociation; unchanged legacy metadata is not normalized retroactively. Pending creation fields are local dirty state only, never persisted as competing content. See docs/instructor-studio/section-creation-101848f.md.

## 2026-12-03 — один guard для локального и маршрутного перехода assessment

StudioDraftScope агрегирует dirty/saving дочерних форм и переиспользует useStudioDraftGuard; локальный lesson picker обязан явно подтверждать переход. Baseline обновляется успешным ответом, более новый ввод сохраняется. Черновики только in-memory. Review POST блокирует поля до ответа; успешное решение может локально заменить лишь уже авторизованную строку с тем же ID и большей revision, чтобы сбой следующего GET не возвращал старые действия. Серверные locks, revision и permissions остаются окончательной проверкой. См. docs/instructor-studio/d7-3-assessment-review-ux.md.

## 2026-12-03 — publication UX следует полному серверному snapshot

Полный набор семи boolean gates обязателен для сообщения готовности; cached snapshot при loading/error не является подтверждённой готовностью. Stale pending выводится только из полного существующего контракта (assessment acknowledgement снимается при fingerprint mismatch), не создаёт новый request status. Exact lesson CTA разрешён лишь при однозначном сохранённом контексте; иначе общий assessment editor. Lesson selection через query валидируется по текущему курсу и использует единый StudioDraftScope, а не второй local confirm. Backend requirements/fingerprint/permissions остаются окончательной проверкой. См. docs/instructor-studio/d7-4-publication-readiness-permissions.md.


## 2026-12-04 — создание курса защищает draft; pending write защищает выход

Новый course draft участвует в существующем Studio guard, а его поля блокируются на время create POST. Redirect происходит после commit принятого baseline, чтобы собственный успешный create не вызывал discard-dialog. Для lesson dirty guard учитывается action.busy даже после возврата полей к старому baseline: незавершённый запрос всё ещё может изменить сервер. Более новый ввод продолжает сохраняться существующим snapshot acknowledgement. API, правила публикации и security не меняются. Подтверждено настоящим isolated Firefox+Django D7.5; см. docs/instructor-studio/d7-5-integrated-qa.md.


## 2026-12-07 — reflow и descriptions без изменения upload contract

При увеличении текста grid/flex-дети должны допускать shrink (`minmax(0,…)`, `min-width:0`), а длинные локализованные слова — перенос. Нельзя маскировать overflow глобальным clipping или уменьшением шрифта. Shared upload Input связывает instance-scoped hint с полем и объединяет существующие aria-describedby IDs; только реальные file validation errors объявляют file-invalid. Лимиты и lifecycle остаются на существующем контракте. D8.1 подтверждён432 actual Firefox geometry cases и isolated API503 retention; DOM semantics не заменяют проверку экранным диктором. См. docs/design/D8_1_REFLOW_ACCESSIBILITY.md.


## 2026-12-07 — motion следует подтверждённому состоянию, не меняет workflow

Studio SaveStatus — presentation над текущими busy/error/dirty и acknowledged success. Новые edits выше старого success; начальный clean нейтрален. Один polite status, подробная ошибка — прежний alert; generic error status не дублирует announcement. Финитные CSS120–180ms эффекты включены только при no-preference; закрытие AI Guide немедленно сохраняет существующий focus lifecycle. Lesson completion check разрешён только существующим server-confirmed gate, без particles/optimistic percentages. Native Profile progress и уже корректные disclosure animations не заменяются ради единого эффекта. D8.2 owner numbering имеет приоритет над предложенной D8.0 таблицей; последующие стадии требуют отдельного задания. См. docs/design/D8_2_MICROINTERACTIONS.md.


## 2026-12-08 — accessibility evidence разделяет DOM, native zoom и AT

Контраст translucent UI проверяется на реальном composited backdrop, не только opaque surface token: light secondary усилен до#3B5365 после подтверждённого4.462:1 hero sample; measured after min5.051:1. Regression закрепляет samples, не обещает все animation frames. Firefox `browser.fullZoom` в общей Marionette/BiDi session меняет effective CSS viewport/DPR без root/CSS zoom; такие результаты отдельно от root200% из D8.1/D8.2. DOM/keyboard automation не заменяют AT/cross-engine acceptance: отсутствующий Chromium и недоступный DISPLAY для Orca остаются явными ограничениями. Не исправлять speculative dialog/live-region риски без воспроизведения. См. docs/design/D8_3_ACCESSIBILITY_QA.md.


## 2026-12-08 — оптимизация по measured workload, не по предупреждению bundler

D8.4 сохраняет ASCII glyph grid через Canvas row batching лишь при supported letterSpacing и одинаковых реальных advance всех authored glyphs. Context принадлежит компоненту с default0px tracking; metric cache инвалидируется при font/cell change и fonts.ready, несовместимые браузеры/шрифты используют прежний per-character path.6 actual Firefox RGBA comparisons0differences; Canvas microbench улучшен, whole-page/sustainedFPS не обещаются. Lazy entirecatalog отклонён несмотря на меньший entry: primary hero не должен получать лишнюю ступень ради warning. Main>500kB остаётся documented debt. Public performance comparisons обязаны явно проверять одинаковое auth state: reused synthetic session может сделать anonymous baseline несопоставимым с final. Raw ResourceTiming/короткий RAF sample не равны fieldCWV/INP/CLS. См. docs/design/D8_4_PERFORMANCE.md.


## 2026-12-09 — compact summary отделяет вторичную позицию вопроса

Увеличенный текст требует реальной точки переноса между primary summary label и secondary position: inline margin не заменяет её и может соединить соседние text fragments в длинное слово. В quiz navigation secondary span теперь block с4px block gap и anywhere wrapping; native details, локализации, scoring и desktop hidden-summary сохранены. Structural/SSR regression дополняется actualFirefox320/root200 measurements321→308px и324-state rerun; отсутствие ошибок в synthetic fixture само по себе не является полной browser/AT приёмкой. См. docs/design/D8_5_FINAL_REGRESSION.md.


## 2026-12-21 — A0 принят, A1.0 фиксирует архитектуру без реализации

Сохраняем Django/DRF + React/Vite LMS и official services. Shared lightweight Python Agent Core обслуживает AI Course Architect и Tutor; текущий AI Guide контракт остаётся совместимым. Personal paths и formative Learning Engine не подменяют official courses/progress/quiz/review/certificates. Validated schemas + predefined React blocks, single DB-backed worker/polling, SQLite isolated pilot; PostgreSQL оценивается до concurrent production workers. Lexical permission-aware retrieval сначала, semantic после evaluation; Tavily лишь initial candidate, vision capability отдельно позже. Нет RL, unrestricted execution, automatic video generation, autopublish или новых microservices.

A1.1 допускает отдельно разрешённый маленький real tool-calling proof на synthetic public data **до** durable runtime. Mock не является доказательством model-selected calls. Live/paid calls, зависимости, внешняя обработка реальных данных, schema/migrations и production changes требуют своих approvals. A1.0 их не разрешает. Архитектурные детали с пометкой «предложение» не становятся реализованными/утверждёнными API. [Baseline](../architecture/A0_AI_COURSES_2_ARCHITECTURE.md), [A1.1 gates](../architecture/A1_1_FEASIBILITY_PLAN.md).

F0 uncommitted, production SMTP не проверен; F1 прерван и не возобновляется здесь. F2/F3/F4/F6/F7 сохранены; требования F5 отображаются в A4/A8. Historical reports не переписываются; актуальные source findings имеют приоритет над старым отрицанием AI provider/production settings. Impeccable sidecar sync — отдельная задача.

## 2026-12-21 — A1 live gate требует pre-dispatch bound, не post-hoc usage

Owner A1 FULL разрешил three checkpoint commits и synthetic inference в cumulative USD0.05/9 requests/12 tools/12000 input/4000 output. Checkpoint completed `6cff50d`/`f6bc56d`/`01579c0`; A1 implementation остаётся uncommitted. Byte payload+2048 framing не доказан как upper bound; после независимого security review эвристика удалена. Default использует documented model context ceiling131072 и блокирует dispatch против input allowance12000. Live usage0, не объявлять agenticity по mocks. Перед live дополнительно нужны hard total deadline и enforced caller ledger lock. A1.2–A1.6 gated, не начаты; F1/SMTP и official course/certificate boundaries без изменений. [Ledger](../architecture/A1_EXECUTION_STATUS.md).

## 2026-12-23 — Course Generator MVP

- Личная программа и черновик курса — одна модель `LearningPlan` с разным `kind`: одинаковые версии,
  подтверждения и генерация, разные права и разный итог.
- Результат модель сдаёт через инструменты с закрытыми схемами. Сервер возвращает замечания, и модель исправляет
  работу в том же запуске. Причина: Groq не сочетает structured output с инструментами.
- Порядок «каталог → источники → программа» проверяет сервер, а не подсказка модели.
- Ключ ответа принимается, только если подтверждён дословной цитатой; иначе вопрос отклоняется или помечается.
- Подтверждение действует на точный хеш содержания. Любая правка требует нового подтверждения.
- Перенос в Studio создаёт только неопубликованный курс; существующие проверки публикации не ослаблены.
- Прогресс личных программ не смешивается с официальным прогрессом, тестами и сертификатами.
- Расход LIVE хранится в БД стенда. Старый JSON ledger A1 остаётся историческим и не изменяется.
- MVP включается отдельной конфигурацией. Подключение к рабочей БД — отдельное решение с backup и миграцией.

## 2026-12-24 — Свой поиск по документации

- Ищем по каталогам, которые сайты публикуют сами (индекс Sphinx, llms.txt, sitemap, список MDN), а не обходим страницы.
- Поисковые страницы и `/api/`, закрытые в robots.txt (MDN, Epic), не используются.
- SearXNG и сбор выдачи Google отклонены: IP серверов блокируют. Свой индекс всего интернета не нужен.
- Новый сайт — одна функция каталога в `CATALOGS`, слова в `ALIASES`, страницы в `FIRST_STEPS` и домен в `DEFAULT_DOMAINS`.
- Tavily остаётся переключателем до сравнения на реальных курсах.

## 2026-12-24 — Генератор на основном сайте

- Те же приложения и таблицы, что на стенде; стенд остаётся для экспериментов на отдельной базе.
- Доступ только персоналу (`AGENT_STAFF_ONLY`). Остальным сервер отвечает 404, интерфейс ничего не предлагает.
  Право проверяется и при постановке задания в очередь.
- Включает генератор файл разрешения вне Git, а не код: без файла внешних запросов нет. Тесты этот файл не читают.
- Общий бюджет и дневной лимит на человека; неизвестный исход считается по верхней границе.
- Открывать ученикам — отдельное решение после оценки реальных занятий и отключения передачи данных OpenAI.

## 2026-12-24 — ИИ-инструменты и наглядность в занятиях

- «С ИИ» не означает ИИ, встроенный производителем программы. Инструменты выбираются под задачу: список сервисов
  `learning/toolbox.json` пополняется строкой, MCP-серверы и скиллы ищутся на GitHub в момент генерации.
- Модель выбирает только ID картинки или видео. Адрес, автора и лицензию ставит сервер, поэтому выдумать их нельзя.
- Скриншоты интерфейсов не генерируем: они были бы поддельными. Чужие берём только с открытой лицензией.
- Видео — только через YouTube Data API: там есть отметка об оплаченной рекламе. Плеер загружается по нажатию.
