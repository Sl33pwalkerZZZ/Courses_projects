# Learning Protocol v1 — проект, не действующий API

2026-12-21 / A1.0. Утверждены validated schemas и predefined React components.
Приведённый envelope — **предложение**, не новый сериализатор и не миграция.
См. [baseline](A0_AI_COURSES_2_ARCHITECTURE.md) и [Core](AGENT_CORE.md).

## Границы

Официальные `Lesson.text_content` и `LessonLearningContent.source_sections` сохраняются.
Их нынешние title-based anchors обслуживает `studio/section_renames.py`; media pairing
учитывает существующий `after_section` и однозначный video/VTT. Новая схема не повод
переписать legacy lesson IDs/headings/attachments. Future adapter читает legacy format.
Личный learning unit не добавляется автоматически в официальный denominator progress.

## Минимальные A3 foundations перед A2

Согласовать versioned envelope, stable unit/block IDs, language, objectives, source
references и bounded block types. Написать validators и фикстуры до генерации path.
Для A2 нужен контракт curriculum/unit summary; полный renderer, sessions, attempts
и адаптация могут быть следующими стадиями. Это устраняет зависимость A2 от всей A3.

```json
{
  "schema_version": "learning-unit/v1",
  "unit_id": "synthetic-unit-01",
  "language": "ru",
  "title": "Учебный пример",
  "objectives": ["Объяснить принцип на примере"],
  "sources": [{"source_id": "synthetic-source-01", "locator": "section-1"}],
  "blocks": [
    {"id": "block-01", "type": "explanation", "text": "Синтетическое объяснение"},
    {"id": "block-02", "type": "quiz", "question": "Выберите пример",
     "choices": [{"id": "a", "text": "Вариант A"}, {"id": "b", "text": "Вариант B"}]}
  ]
}
```

Это демонстрационный public payload; правильный ответ не помещается в student payload.
`grading_spec` хранится на сервере отдельно и ссылается на stable choice IDs, не индекс.
Формальная JSON Schema, version compatibility, limits и migration policy ещё не созданы.
Во всех schemas: `additionalProperties: false`, type/enum/length/count limits,
уникальность IDs, valid source references, запрет неизвестных block types.

## Renderer contract

Начальный allowlist: explanation, code_example, quiz, feedback, resource.
Диаграммы/интерактивность позже — из зарегистрированных templates с validated props.
Никаких HTML/JS/JSX/SVG от модели; code отображается escaped и не исполняется.
URL разрешаются через source registry и проверку схемы/назначения; текст не даёт
модели право загрузить произвольный ресурс. Сохраняются readable themes, RU/KK/EN,
keyboard/focus, mobile reflow и reduced motion. Нет генерации новых React-компонентов.

## Оценивание

Learning Engine проверяет template-bound ответы детерминированно. Детерминированный
checker не делает выдуманный моделью answer key истинным: сначала verified templates
и source-grounded validation, disputed content не засчитывается как official grade.
Formative результаты → личный unit/session/attempt, не `QuizAttempt`, approved assignment,
сертификат или lesson completion. Не менять официальные scoring/70%/rubric gates.

## Минимальные A8 foundations перед A2

Source registry (ID, provenance, version, visibility, external-processing consent),
permission-aware lexical lookup, bounded excerpt contract и synthetic ACL fixtures.
Начать с разрешённых summaries; protected text только при current enrollment/author
access и отдельном разрешении внешней обработки. FTS5 availability в локальной SQLite
проверена в A0; качество русского/казахского поиска ещё не измерено.

Полные KnowledgeDocument/Chunk/IndexVersion, semantic embeddings и управление индексом
не требуются перед первым A2. При переходе к semantic retrieval сначала измерить
RU/KK/EN relevance/ACL recall и стоимость, потом выбрать model/storage. Не вводить
FAISS и отдельную vector DB одновременно без доказанной необходимости.

## Версионирование

Предложение: immutable PathRevision → ordered units → stable block IDs; attempts
указывают конкретную revision. Новая генерация не затирает старый progress/feedback.
Schema validation проводится до persistence и рендера; invalid output не становится
учебным материалом. Retention, deletion и migrations утверждаются отдельно.

## Реализация — 2026-12-23

Минимальная версия протокола действует в `learning/protocol.py` для личных программ и черновиков курсов.
Текст выше остаётся исходным проектом; официальный формат уроков не изменён.
