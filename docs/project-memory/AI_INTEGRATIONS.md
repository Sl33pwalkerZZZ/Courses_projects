# AI Integrations

## 2026-12-22 — A1 live/shared runtime

Groq20b real tool-calling и actual persistent worker на synthetic LMS verified.
9attempts total,5tools, first403 actual UNKNOWN/fullreserve retained; conservative
USD0.02308929. Никаких следующих live calls при exhausted9request cap.
No provider/model switch/new SDK/billing activation. Default live disabled; external data
approval требуется отдельно, real student payloads не использовались. [Evidence](../architecture/A1_PROVIDER_FEASIBILITY.md).


**Актуализация:** 2026-12-21 / A1.0. Старый вывод аудита 2026-11-09 об отсутствии runtime provider был верен для того bounded scan, но больше не описывает текущий код. Исторический аудит не изменялся.

## Существующий runtime AI Guide

- `courses/ai_guide.py`: stateless standard-library HTTP клиент Groq; default model `openai/gpt-oss-20b`, env configuration. Секреты не читаются для документации и не включаются в неё.
- `courses/ai_guide_views.py` и `courses/urls.py`: `/api/ai-guide/`, authenticated current lesson access, safe errors, private/no-store и throttle 12/min.
- Контекст — allowlisted title/text текущего разрешённого урока, максимум 16000 символов; max completion 1200 tokens, HTTP timeout 25 s и bounded response. Не включает assessments, submissions, files или remote URLs.
- `frontend/src/components/learning/AIGuide.jsx`, `frontend/src/utils/aiGuide.js`: локальная история, cancellation/focus/session isolation. Сервер не получает полноценную chat history. Контракт `{answer}` сохраняется.
- Это **не** model-selected tool loop, не RAG и не полноценный Tutor. Наличие исходника/исторического live smoke не доказывает availability текущего аккаунта. В A0/A1.0 model API calls не выполнялись.

## Утверждено к планированию, ещё не реализовано

Два агента на общей lightweight Python основе, deterministic Learning Engine, permission-aware lexical retrieval, typed React blocks. AI Guide — compatibility entry будущего Tutor. Полный baseline: [A0](../architecture/A0_AI_COURSES_2_ARCHITECTURE.md). [A1.1](../architecture/A1_1_FEASIBILITY_PLAN.md) проверяет реальный tool protocol на synthetic public dataset по отдельному разрешению, до durable worker.

Tavily — candidate, не подключённый сервис. Vision adapter — будущая отдельная capability; текущий text-only model не видит screenshots. Семантический поиск только после evaluation. Live/paid calls, dependencies, внешняя обработка реальных текстов, provider retention и account limits требуют отдельного approval. Ни LangGraph/Celery/vector DB, ни новый Agent Core в A1.0 не устанавливались.

## Course-production TTS

- The Module 4 production workflow used the Silero `v5_cis_base_nostress` checkpoint and Russian `ru_roman` speaker. The project documents the MIT-licensed CIS base exception and includes the relevant `LICENSE_CIS` notice with approved deliverable provenance.
- The local helper source is reported as `course_assets/module_4/voice_candidates/prepare_roman_module4.py`; Module 4 source assets and canonical manifests identify the final narration and processing methods. Production generation is an offline asset workflow, not a deployed service.
- PyTorch/model cache and the isolated evaluation environment were local, not application dependencies or tracked production requirements. Reproduction may need separately provisioned compatible Python/PyTorch/checkpoint assets; verify the provenance document before regeneration.
- Earlier ElevenLabs Free and eSpeak outputs are historical/legacy comparison assets, excluded from the approved Module 4 production manifest. Do not reintroduce them as active narration without content-owner approval.
- Lesson 12 noise simulation/filtering uses conventional DSP where documented; do not claim it is AI denoising.

## AI technologies taught, not called by the platform

Course titles and import data cover language models, prompt engineering, research/knowledge workflows, n8n automation, document work, local LLMs, image generation, TTS/transcription and CapCut. The course source data and management commands author this curriculum. They do not establish app-side model API calls.

## Unknowns

- No complete audit of every local model cache, untracked generation script, external integration or production environment was performed.
- No inference provider credentials or secrets were read. Do not inspect or disclose them for routine documentation updates.
- Будущая реализация следует A0 baseline и отдельным approval gates; data-handling/security/licensing проверяются до подключения провайдера или реальных материалов.

Evidence: [technical inventory, AI section](../project-audit/01-technical-inventory.md#e-ai-and-intelligent-feature-inventory), [media audit, audio/TTS and licensing](../project-audit/03-media-and-production-audit.md#c-audio-tts-and-subtitle-production).

## A1.1 update — 2026-12-21

Новый provider adapter и synthetic tool-loop проверяются offline; live inference0. Budget input gate fail-closed, tool/chat framing upper bound не подтверждён. Это не внедрённые agents/RAG/Tutor. Existing Groq Guide остаётся прежним; actual account/model availability этой задачей не проверена. [Evidence/limitations](../architecture/A1_PROVIDER_FEASIBILITY.md).

## 2026-12-23 — Course Generator MVP

Программы и занятия — `gpt-5.4` (OpenAI), Tutor — `openai/gpt-oss-120b` через существующий Groq-адаптер; поиск — с 2026-12-24 свой индекс документации (`learning/search.py`), Tavily (`learning/web.py`) по переключателю, basic,
по списку разрешённых доменов. Оба выключены до `./run.sh mvp authorize`. Модель проверена 2026-12-23 на малой
выборке (53 запроса, $0.0425), поиск не проверялся. Тексты уроков платформы внешней модели не передаются.
С 2026-12-24 генератор также обращается без ключа к GitHub Search и Wikimedia Commons, а с ключом `YOUTUBE_API_KEY` — к YouTube Data API;
наружу уходит только поисковый запрос модели. MOCK — детерминированный алгоритм, не модель.
