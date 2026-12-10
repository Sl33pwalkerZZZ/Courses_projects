# D7.2a — Course metadata draft safety

2026-12-01. Ветка `design/d6-learning-profile`, HEAD `ab28f5f`. Сохранены D6.1–D6.6, локальный settings и существующие untracked. Без staging/commit/push; D7.1/D7.2b/D7.3–D7.5 не начаты.

## Подтверждённое воспроизведение до исправления

Настоящий React Studio + Django API, Firefox143.0.3, синтетический курс: открыть metadata → изменить title → перейти в Curriculum → вернуться в Settings. Предупреждения не было; вернулся прежний серверный title. [Результат](evidence/d72a/reproduction.json).

Причина: CourseForm хранил только локальный useState без saved baseline и navigation guard. Размонтирование формы теряло draft. S2.1 защита урока ранее не распространялась на metadata.

## Реализация

- `studioCourseDraft.js`: явная форма шести полей (`title`, `description`, `direction`, `level`, `enrollment_mode`, `language`). Направление нормализуется к select string; API object/числовой ID не создаёт ложный dirty-state. Возврат к исходным значениям снимает dirty-state; строки не обрезаются самовольно.
- `useCourseMetadataDraft.js`: текущий draft и baseline; ref хранит актуальный ввод. PATCH отправляет snapshot. При успехе baseline становится серверным; server-normalized form заменяет ввод только если он совпадает с отправленным snapshot. Новые изменения остаются в форме и dirty. Ошибка не подтверждает baseline и не сбрасывает поля.
- CourseSettings сохраняет `key={course.id}`. Refresh того же workspace не переинициализирует draft, другой course/session получает отдельное состояние. Общий API/action сохраняет auth-generation isolation, cancellation на unmount и синхронную защиту от повторного запроса.
- Переиспользован S2.1 guard: `useDirtyLessonGuard` принимает необязательный translation key, прежний lesson key остаётся default; alias `useStudioDraftGuard` использует тот же механизм. Router/POP implementation не переписывался.
- Для существующего неопубликованного курса guard активен при dirty **или pending**. Это важно, когда автор возвращает поля к старому baseline во время запроса: pending write ещё может изменить сервер. В это время status сообщает «Сохранение…», а не clean-state.
- Поля metadata существующего черновика доступны во время save; submit busy-disabled, form aria-busy, повторные submit блокируются существующим action lock. Сохраняются Notice и серверная валидация.
- Native confirm локализован RU/KK/EN; Stay оставляет draft, Discard продолжает исходный переход. beforeunload использует native browser механизм. Custom UI не может гарантировать блокирование закрытия вкладки/процесса.

Объём ограничен metadata **существующего черновика**. NewCourse/WordImport сохраняют прежнее поведение, включая disabled fields во время записи; защита их multi-stage/create flows не добавлялась. Quiz/assignment draft guards не реализованы. Published lock остаётся прежним. Новых библиотек, backend endpoints, моделей, migrations и CSS-редизайна нет.

## Фактическая browser verification

Изолированная `/tmp/d72a-qa/isolated.sqlite3`, MEDIA_ROOT `/tmp/d72a-qa/private`, PUBLIC_MEDIA_ROOT `/tmp/d72a-qa/public`, отдельный `qa_settings.py`. Пути проверены до migrate/создания fixtures. Настоящий Django8272, Vite5272 с proxy только на8272, отдельный Firefox profile/BiDi9273. Рабочая SQLite не использовалась для мутаций.

Временный QA middleware только для PATCH синтетического курса1 возвращал контролируемую503 или задерживал настоящий серверный ответ. Это failure injection на настоящем API, не замена API mock-адаптером. Успешные сохранения проверены повторным открытием формы с серверными данными.

**24 browser assertions PASS**, [результаты и native prompts](evidence/d72a/browser-results.json):

- Initial clean, edit dirty, revert clean.
- Вкладка: Stay сохраняет текст; Discard открывает Curriculum и не сохраняет draft.
- Browser Back: Stay сохраняет route/draft; Discard возвращает на предыдущую вкладку.
- Синтетически dispatched beforeunload event отменяется при dirty и не отменяется при clean. Реальное закрытие вкладки/аппаратный browser quit этим не проверены.
-503 сохраняет ввод и dirty-state.
- Pending aria-busy, disabled submit и доступные поля.
- Stay во время pending сохраняет newer input.
- Повторный click/requestSubmit даёт ровно один PATCH.
- Старый ответ с последующим workspace refresh сохраняет newer draft и dirty-state.
- Следующий successful save делает baseline clean; reopen возвращает сохранённый title.
- RU/KK/EN native confirm и status; после Stay focus остаётся в поле.
-390px обе темы без document overflow; другой курс не наследует draft.

[Скриншот](evidence/d72a/dirty-editor.png) просмотрен: новый status читаем, общий Studio layout сохранён. Это не полная D7 visual acceptance: общий контраст существующих action buttons, весь tablet range, Chromium, screen reader и native hard-reload prompt требуют отдельных проверок. Клики/ввод управлялись WebDriver script, native confirm обработан BiDi; полного keyboard-only authoring пути этот прогон не доказывает.

Первые QA scripts имели ошибку ожидания: URL менялся до окончания lazy-render, следующий click попадал в прежнее дерево и заменял history entry либо не находил ссылку во время Suspense. После ожидания готовности реального route сценарий прошёл без изменения router-кода. Один повтор также использовал сохранённый EN язык при RU assertion; язык прогона теперь задан явно. Эти неуспешные automation attempts не засчитаны как успешные проверки приложения.

## Regression coverage и команды

Новые unit tests покрывают нормализацию, clean/dirty/revert каждого поля, successful server normalization, newer-edit race, возврат к старому baseline во время pending, наличие RU/KK/EN copy. Existing lesson draft/navigation/session тесты сохранены; интерактивное поведение дополнительно проверено mounted браузером, не только SSR/source assertions.

Из `frontend/`:

```sh
node --test --test-isolation=none tests/studio-*.test.mjs tests/instructor-studio.test.mjs tests/instructor-permissions.test.mjs tests/session-isolation.test.mjs
node --test --test-isolation=none tests/*.test.mjs
npm run lint
npm run build
```

Промежуточный focused79PASS и полный542PASS были выполнены до последнего pending-revert regression. Финальные результаты указаны ниже. Django regression suite не запускался: backend код/контракты не менялись; настоящий API использовался в изолированном browser прогоне.

Нативный `frontend_reviewer` выполнил read-only source review, затем повторно проверил pending guard delta; блокеров не нашёл. Сам reviewer тесты и браузер не запускал.

## Ограничения

- Guard наследует ограничения действующего BrowserRouter механизма: UNSAFE_NavigationContext и history.state.idx. Router upgrades требуют повторного browser Back теста; foreign same-document history entries без idx не получают полного rollback.
- Abort/Discard не гарантирует откат уже принятого сервером PATCH. Отмена сетевого ожидания не равна транзакционному undo. При возвращении нужно читать актуальное серверное состояние.
- Draft находится только в памяти, не переживает принудительное закрытие браузера. beforeunload может быть подавлен самим браузером.
- Многопользовательские concurrent edits без backend revision/ETag не решаются frontend baseline; контракт не менялся.
- Quiz/assignment/Create/Import расширение защиты требует отдельного согласованного этапа.

## Изменённые файлы

- `frontend/src/pages/instructor/CourseEditor.jsx`
- `frontend/src/components/instructor/useLessonDraft.js`
- `frontend/src/components/instructor/useCourseMetadataDraft.js` — новый
- `frontend/src/utils/studioCourseDraft.js` — новый
- `frontend/tests/studio-course-draft.test.mjs` — новый
- `frontend/src/i18n/locales/{ru,kk,en}.json`
- Этот отчёт, `evidence/d72a/` —3 файла, CURRENT_STATE.md и DECISIONS.md.

Все остальные D6 изменения и существующие untracked материалы сохранены.

## Финальный результат

- Studio/navigation/session:130/130PASS. Полный frontend:543/543PASS. Lint/build/whitespace:PASS.
-2132 baseline file hashes проверены: пропавших0, отличия только разрешённых D7 metadata source/translation файлов и обновлённой project-memory. Working SQLite/settings SHA-256 неизменны. Index пуст, HEAD/release ref ab28f5f.
- Новые QA processes остановлены; временные файлы сохранены. D7.2a готов к review владельца, следующие стадии не запускались.
