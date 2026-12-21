# AI Courses — Project Overview

**Knowledge-base актуализация:** 2026-12-21 / A1.0
**Основание:** source и dated audits; новые Course 8/10 publication и policy flags проверены read-only в A1.0. Старые lesson inventories остаются датированными свидетельствами.

AI Courses is an existing educational platform for publishing courses, teaching lessons, tracking learning, and managing course delivery. Students browse published courses, request or begin enrollment according to course policy, study protected lessons and media, complete optional quizzes or assignments, and view progress or certificates when configured. Authors manage their own courses through Instructor Studio; administrators handle privileged publication, enrollment, role and certificate workflows.

The platform combines a Django REST Framework backend with a React/Vite browser application. SQLite is the configured local database. The application supports JWT sessions, role- and ownership-based authorization, enrollment approval, protected instructional content, lesson completion, quizzes, teacher-reviewed submissions, course reviews, certificates, RU/KK/EN localization, light/dark themes, and responsive interfaces. See [ARCHITECTURE.md](ARCHITECTURE.md) and [FEATURE_FILE_MAP.md](FEATURE_FILE_MAP.md) for implementation locations.

Course content хранится в Django records и canonical JSON/importers. Course 10 (`ai-media-content`) содержит 6 модулей и 16 уроков по предыдущему content audit; Lesson 115 и Module 6 уже интегрированы. Это не свежий полный F1 inventory. A1.0 read-only подтверждает: Course 8 published, Course 10 unpublished, его certificate policy и issuer approval выключены. Содержание/ученические записи не изменялись. F1 прерван; описание Course 10 всё ещё требует отдельной owner-approved коррекции.

В runtime существует Groq AI Guide, не полноценный agent/RAG. `config/production.py` реализован в source, но deployment и production SMTP не считаются проверенными. D6–D8 checkpoint — `0ac92a9` + `5eaa04b`; F0 uncommitted. Актуальная документация: [AI integrations](AI_INTEGRATIONS.md), [A0 architecture](../architecture/A0_AI_COURSES_2_ARCHITECTURE.md), [roadmap](ROADMAP.md).

## Operating principles

- Read [CURRENT_STATE.md](CURRENT_STATE.md) and check `git status` before any development.
- Preserve all modified and untracked work. Do not reset, clean, or discard it.
- Treat canonical course sources, database records, protected media and learner progress as separate assets with explicit ownership and approval boundaries.
- Use isolated test databases; never infer that a development database is disposable.
- Never expose secrets or personal learner information in reports.
- Keep generated media, local configuration, SQLite databases, backups and experimental candidates out of Git unless individually reviewed and explicitly intended for version control.
- Record durable architectural decisions in [DECISIONS.md](DECISIONS.md), and update [CURRENT_STATE.md](CURRENT_STATE.md) after a substantial development phase.

## Detailed evidence

- [Technical inventory](../project-audit/01-technical-inventory.md)
- [Course content and database audit](../project-audit/02-course-content-and-database-audit.md)
- [Media and production audit](../project-audit/03-media-and-production-audit.md)
- [Technical quality, security and reliability audit](../project-audit/04-technical-quality-and-bug-audit.md)

## Documentation map

There is no repository-root README in this checkout. `frontend/README.md` is the default Vite template; `quizzes/README.md` documents the quiz workflow. The `docs/` tree contains dated course plans, implementation reports, asset manifests, design-phase notes and audit reports. Several are historical snapshots and can conflict with later completion reports or current manifests. Prefer the current state page and dated completion records, then inspect the live source/manifest before relying on an old plan. Do not delete or rewrite historical records as part of routine development.

Known reconciliation points: root AGENTS ещё называет Amethyst Motion/Cinematic, но DESIGN/PRODUCT и текущий approved UI используют Obsidian / Frost / Aqua. Исторические audits о Lesson 115/Module 6/AI provider не являются текущим состоянием; они сохраняются без переписывания evidence. Старые Course 8 canonical differences и Module 3 manifest notes требуют отдельной проверки владельцев, а не автоматической правки данных.
