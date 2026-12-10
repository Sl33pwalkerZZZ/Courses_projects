# D6.6 — Final Integrated Learning Experience QA

Дата: 2026-12-01. Ветка `design/d6-learning-profile`, HEAD `ab28f5f`.

## Продолжение и границы доказательств

D6.1–D6.5 сохранены без commit/staging. При возобновлении: 24 изменённых tracked-файла и 63 untracked entries. Старый `/tmp/d66-qa` отсутствует. Его скриншоты, логи и скрипты восстановить не удалось. Ниже прошлый подтверждённый прогон отделён от повторённых проверок; полный E2E не объявляется заново выполненным.

Изолированное окружение этого прогона: `/tmp/d66-resume/qa_settings.py`, SQLite `isolated.sqlite3`, отдельные `private/` и `public/`; Django8266 и Vite5266. До migrate/создания синтетических пользователей проверены разрешённые пути. Vite `/api` направлен только на8266, не на рабочий сервер8000. Рабочую базу не копировали и не использовали для мутаций. Firefox143.0.3 запускался с отдельными временными профилями через WebDriver BiDi; новых пакетов/браузеров нет.

## Подтверждённый предыдущий интеграционный прогон

По подтверждённым результатам предыдущей сессии (новые временные артефакты их не заменяют):

- Настоящие UI/API регистрация, вход, заявка на зачисление, одобрение и доступ.
- Синтетические защищённые видео/аудио декодируются; Range206, перемотка и WebVTT работают. Это не новый прогон всех реальных MP4 курса10.
- AI Guide: вопрос, loading, ошибка провайдера, retry, clear, Escape и восстановление фокуса; замокан только внешний провайдер, не Django API. Реальный Groq не проверялся.
- Quiz:10/15 →66.67%/не пройден,11/15 →73.33%/пройден при70%; обе попытки сохранены. Завершение урока независимо от quiz.
- Ошибка отправки сохраняет текст/файлы; pending защищает ввод/дубликаты. Версия1 отклонена преподавателем, версия2 одобрена92/100; история, четыре критерия, feedback и права файлов работают.
-100% только после явного завершения уроков; выдача сертификатов отключена, сертификат не создавался.
-27 HTTP-проверок доступа: посторонние, чужие отправки/результаты, просроченный JWT, отдельные grants одного файла, отзывA с сохранениемB, Range и отсутствие публичной выдачи медиа.
- Django:243 PASS/1 SKIP на in-memorySQLite. Файловый прогон имел ошибку очистки streaming fixture, разобранную ниже.

Это синтетический интеграционный сценарий, а не изменение/полное повторное прохождение рабочего курса10.

## Переполнение320px /200% корневого текста

Причины установлены в настоящем приложении с тестовым Django, не предположены по скриншоту:

1. `.assignment-instructions-rubric dd`: `flex-shrink:0` удерживал RU диапазон «0–25 баллов (целые числа)» шириной415.57px. Document scrollWidth468px при viewport320px. Исправление: `min-width:0; max-width:100%; flex-shrink:1; overflow-wrap:anywhere`.
2. EN/KK заголовки внутри `.lesson-material-assignments` не имели переноса длинных слов при увеличенном тексте. Добавлен унаследованный `overflow-wrap:anywhere` только контейнеру заданий.
3. В KK оставалось переполнение336px от `.lesson-completion`: flex-child с auto minimum не сжимал текст. Добавлены `min-width:0; overflow-wrap:anywhere` только текстовому дочернему div.

Это D6-компоненты, не shared shell. Размер текста не уменьшен, overflow не спрятан, рубрика/тексты/семантика не изменены. CSS регрессии дополняют фактическую браузерную проверку, не заменяют её.

## Повторная браузерная проверка

Настоящий Firefox + React + изолированный Django, синтетический студент:

-30 вариантов урока:1440/1024/768/390/320 ×light/dark×RU/KK/EN. Без горизонтального overflow. Sidebar раскрыт на1440, compact на1024 и ниже; один AI Guide.
- Ещё6 вариантов320px с root font-size200%, обе темы и все языки: overflow отсутствует после трёх точечных исправлений.
- Guide: открытие одного panel, Escape закрывает, фокус возвращается toggle.
- Дополнительно урок и Profile320px/200%EN: scrollWidth308px при viewport320px. Представительные скриншоты просмотрены.
- Обычный CSS/root text-size тест не равен реальному browser text-only zoom или полной проверке WCAG. Native200%zoom, Chromium, screen reader, полный console/FPS-аудит в этой сессии не выполнены. Прежний reduced-motion/state-preservation прогон принят как прежнее доказательство, не повторён.

Доказательства: [матрица](screenshots/d66/browser-results.json), [исходная диагностика](screenshots/d66/overflow-before.json), [дополнительные страницы](screenshots/d66/final-pages.json), [до](screenshots/d66/before.png), [задание после](screenshots/d66/final-assignment-320-en-text200.png), [Profile после](screenshots/d66/final-profile-320-en-text200.png). До/после показывают разные позиции прокрутки; численная диагностика является точным сравнением overflow. Остальные временные логи/настройки: `/tmp/d66-resume/`; временные пути не являются долговечным архивом.

## Файловая SQLite: установленная причина и исправление тестов

`test_stream_close` напрямую вызывал `response.close()` внутри атомарного `TestCase`. `request_finished` вызывает `close_old_connections`; autocommit отличается от настроенного, файловое соединение закрывается внутри внешней транзакции. Следующий тест падает в setUp. SQLite in-memory подавляет close и скрывает ошибку.

Простая дополнительная обёртка `closing_iterator_wrapper` оказалась недостаточна: вложенный wrapper при закрытии response повторно подключает signal. Этот промежуточный вариант не оставлен. Тест прерванного потока теперь закрывает уже начатый штатный `response._iterator` test client: его finally исполняет корректный lifecycle. Сохраняется assert response.closed, добавлен немедленный ORM-запрос для выявления испорченного соединения в том же тесте. Использование внутреннего iterator ограничено тестом, зависит от версии Django и явно проверено файловым прогоном.

В двух attachment-тестах небольшие streaming fixtures полностью вычитываются через штатный test client вместо прямого close; после закрытия проверяется ORM. Production `courses/video.py`, cleanup и авторизация не менялись.

Read-only explorer независимо установил причину. Native frontend_reviewer проверил первое исправление рубрики без блокеров; тесты/браузер он не запускал. Дополнительные локальные wrapping исправления проверены главным агентом и общей матрицей.

## Команды и результаты

Все Django команды: `PYTHONPATH=/tmp/d66-resume:$PWD DJANGO_SETTINGS_MODULE=qa_settings .venv/bin/python manage.py ...`; settings направляет и основную QA, и TEST SQLite только в `/tmp/d66-resume/`.

- `test courses.test_video courses.test_attachments --noinput`:32 PASS, файловая SQLite.
- `test courses.tests courses.test_course_cache courses.test_ai_guide courses.test_video progress.tests progress.test_enrollment_requests progress.test_assignment_submissions progress.test_activity progress.test_selection_maps quizzes.tests studio.test_assignment_reviews studio.test_role_security certificates.tests certificates.test_pdf users.tests --noinput`:244 total,243 PASS/1 SKIP, файловая SQLite. Ошибка закрытого соединения устранена. Skip — проверка отсутствующей PDF-зависимости при установленном ReportLab.
- `check`:0 issues.
- Frontend focused command: `node --test --test-isolation=none tests/assignment-submission.test.mjs tests/profile-loading.test.mjs tests/assessment-readability.test.mjs tests/lesson-workspace.test.mjs tests/ai-guide.test.mjs tests/lesson-video.test.mjs tests/lesson-attachments.test.mjs tests/quizzes.test.mjs tests/session-isolation.test.mjs`.
- Полный frontend: `node --test --test-isolation=none tests/*.test.mjs`; затем `npm run lint`, `npm run build`.

Итоговые frontend counts и сохранность зафиксированы в конце отчёта после завершения команд. Начальный sandbox full run прервался на окружении/fontconfig; его не считаем успешным. Разрешённый повтор завершён отдельно. Первая браузерная матрица обнаружила дополнительные KK/EN дефекты; только последняя матрица считается принятой.

## Изменённые пути этого продолжения

- `frontend/src/components/learning/assignmentInstructions.css`
- `frontend/src/pages/LessonView.css`
- `frontend/tests/assessment-readability.test.mjs`
- `courses/test_video.py`
- `courses/test_attachments.py`
- `docs/design/D6_INTEGRATED_QA.md`
- `docs/design/screenshots/d66/` — перечисленные выше6 файлов доказательств
- `docs/project-memory/CURRENT_STATE.md`
- `docs/project-memory/DECISIONS.md`

Прежние D6.1–D6.5 изменения остаются отдельной сохранённой работой, не переписаны этим этапом.

## Ограничения и рекомендация

D6 готов к ручной приёмке с указанными ограничениями. Нет подтверждённого блокера интеграционного обучения после исправлений. Это не разрешение на публикацию/сертификаты/deploy и не утверждение полной WCAG-сертификации.

Для D8: настоящий browser zoom/экранный диктор, Chromium и более широкий клавиатурный/контраст/performance аудит. Исторически отмечены плотно стоящие download-кнопки и отсутствие явного Cache-Control на некоторых приватных API (`/auth/me/`, `/my/enrollments/`, `/my/activity/`, quiz attempts); последнее — отдельный security follow-up, не доказанная утечка и не ослабление существующей защиты. Общая cache policy вне точечного reflow fix.

D7: Studio-specific визуальные уточнения и проверка вложенных редакторов с сохранением dirty-state, ролей и publication workflow. D8: полный cross-browser/accessibility/performance/regression проход. Ни один не начат автоматически.

## Итоговые результаты

- Focused frontend:213/213 PASS. Полный frontend:532/532 PASS. `npm run lint`, `npm run build`, Django `check` и `git diff --check`: PASS.
- Рабочая SQLite и config/settings.py совпадают по SHA-256 с началом продолжения.1200 baseline file records сохранены, пропавших0; прежние untracked не удалены. Курс10 проверен read-only: is_published=0. Index пуст; HEAD и release ref ab28f5f.
- Тестовые Django/Vite/Firefox остановлены; временные файлы сохранены, working media не использовались для записи.
