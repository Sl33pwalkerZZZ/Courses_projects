# F0 — точечные UX-исправления после обратной связи

Дата: 2026-12-10. Статус: реализация и изолированная QA завершены; требуется review владельца. Production-доставка писем **NOT VERIFIED / BLOCKED**. F1–F7 не запускались.

## Границы и исходное состояние

- Ветка `design/d6-learning-profile`, HEAD `5eaa04bafcbb2bf6aa32b84eb3310f9a0838a65b`.
- D6–D8 сохранены локальными коммитами `0ac92a9` (73 файла) и `5eaa04b` (20 файлов). В начале F0 индекс пуст; единственная tracked-модификация — локальный `config/settings.py`; 82 untracked status entries. Следов частично выполненного предыдущего F0 в исходниках не обнаружено.
- В F0 нет staging, commits, push, merge, переключения веток, reset, stash, clean, migrations рабочей базы или публикации курсов.
- Рабочая SQLite читалась только через `mode=ro`: integrity `ok`, foreign keys без нарушений, Course 8 опубликован, Course 10 неопубликован. Учебный контент, реальные пользователи, сертификаты и медиа не редактировались.
- Все мутации QA выполнялись на новой synthetic SQLite, не на копии с реальными пользователями. Изоляция DB, private/public storage и настроек проверена до создания fixtures.

## F0.1 — поиск уже работал

`frontend/src/pages/CourseCatalog.jsx` выполняет поиск по заголовку в уже полученном списке через `trim().toLocaleLowerCase(...)`; `CatalogFilters` содержит один существующий search control. Backend списка отдаёт опубликованные курсы. Нового поиска не добавлено; каталог сохранён.

В настоящем Firefox проверены один публичный synthetic курс, несколько публичных synthetic курсов, отсутствие private draft в списке, поиск, пустая выдача, reset, клавиатура и RU/KK/EN. Второй synthetic курс опубликован исключительно в QA-базе. Рабочий Course 10 не использовался для имитации второго публичного курса.

**Фильтр сложности не изменён:** название, видимость, значения, метаданные и логика прежние. `CourseCatalog.jsx`, `CatalogFilters` и backend-модель уровня не менялись. Все прежние переводные значения, включая filter/level copy, сохранены; добавлены только recovery/locked-navigation ключи.

## F0.2 — восстановление пароля

Сценарий: Login → «Забыли пароль?» → email → одинаковое нейтральное подтверждение → письмо → новый пароль → подтверждение → обычный вход.

### API и доверие

- `POST /api/auth/password-reset/`: `email`, `language` (`ru`, `kk`, `en`). Для корректно сформированного запроса одинаковый HTTP 200 и `password_reset_requested` для известного/неизвестного адреса, throttling, отсутствующей конфигурации, заполненной очереди и ошибки доставки. Некорректные поля — 400; это не ответ о существовании аккаунта.
- `POST /api/auth/password-reset/confirm/`: `uid`, `token`, `new_password`, `new_password_confirm`. Проверяются штатные Django password validators; недействительная/истёкшая/использованная ссылка — 400, превышение confirm-rate-limit — 429. Успех не выполняет login.
- Эти endpoints анонимные по назначению: не используют старый JWT, refresh или автоматический повтор. Смена сессии/unmount отменяют UI-запрос и подавляют поздний результат. Существующие JWT/CSRF/CORS механизмы не перенастраивались.
- Origin письма берётся только из явно заданного `PASSWORD_RESET_FRONTEND_ORIGIN` либо `AI_COURSES_FRONTEND_ORIGIN`. Host/Origin запроса и клиентские redirect-поля не используются. HTTPS обязателен; HTTP разрешён только для точного loopback в DEBUG. Небезопасная/отсутствующая конфигурация блокирует отправку.
- Письмо локализовано. Неуникальный email обрабатывается как в Django: отдельная UID-specific ссылка для каждого активного аккаунта с usable password; первый случайный аккаунт не выбирается.
- Django reset-token имеет TTL не более часа, либо меньший настроенный `PASSWORD_RESET_TIMEOUT`. Изменение пароля/email инвалидирует токен. Атомарный compare-and-set по прежнему password/email/last_login/is_active предотвращает применение уже устаревшего состояния, в том числе при SQLite без row locking.
- Секрет находится во fragment `/reset-password#...`, не в URL path/query, ответе API или разметке. После чтения fragment удаляется через `replaceState`; токен остаётся в памяти формы. **После reload reset-страницы нужно заново открыть ссылку из письма.** Это осознанное ограничение без сохранения reset-credentials в storage.
- Ответы recovery: `Cache-Control: private, no-store`, `Referrer-Policy: no-referrer`. Ошибки провайдера не интерполируются в логи; используются sensitive decorators. Console/file/custom mail backends отклоняются, чтобы не записывать bearer-ссылки в логи/файлы приложения.

### Отправка, timing и rate limiting

Первоначальный синхронный SMTP-вариант был отклонён независимым security-review: ожидание доставки могло различать известный и неизвестный адрес. В итоговом HTTP request-path **нет lookup аккаунта и ожидания SMTP**: одинаковая ограниченная задача ставится для обоих адресов. Тесты проверяют ноль ORM-запросов в request-path, возврат при заблокированной delivery job, capacity/rejection и закрытие worker DB connections. Это не доказательство идеального constant-time поведения сети.

Без новых пакетов: стандартный `ThreadPoolExecutor`, 2 workers, максимум 16 queued/running jobs. Worker сам закрывает DB connections; SMTP operation timeout ограничен 15 секундами. Очередь **process-local, best effort, не durable**: рестарт процесса или заполнение могут привести к недоставленному письму при прежнем generic confirmation.

Cache-backed лимиты: request — 20/IP/час и 3/email/час; confirm — 40/IP/15 минут и 10/identity/15 минут. Ключи HMAC, без plaintext email/IP/token. Используется `REMOTE_ADDR`, не произвольный `X-Forwarded-For`; cache failure закрывает отправку. Для нескольких production workers нужны общий cache/limiter, проверенная proxy topology и эксплуатационный контроль доставки.

### Что не подтверждено в production

**Live email delivery: NOT VERIFIED / BLOCKED.** В QA применялся только locmem mailer. Рабочий `config/settings.py` не менялся, production SMTP не вызывался. Текущий локальный console backend намеренно не отправляет reset-ссылки. Наличие SMTP-класса или localhost fallback не доказывает доставку.

Перед публичным включением владелец/оператор должен определить доверенный frontend origin, sender, SMTP provider/credentials и TLS, проверить доставку на принадлежащем тестовом адресе, общий rate limit и поведение при рестарте/заполнении очереди. Для гарантированной доставки потребуется отдельно согласованный durable механизм; F0 его не вводит.

Политика SimpleJWT не изменена: уже выданные JWT могут оставаться действительными после смены пароля до своего истечения. Глобальный отзыв всех сессий не реализован этим этапом; это отдельное security/deployment решение.

## F0.3 — закрытые уроки ведут к реальному действию

| Состояние | Действие строки урока |
|---|---|
| Гость | Обычный Link на login с `returnTo` соответствующей страницы курса |
| Авторизован, доступа нет | Обычный fragment-link на существующую панель доступа/заявки |
| Заявка ожидает | Та же панель показывает существующий pending status, без нового login |
| Зачислен | Прежний lesson Link |

`safeCourseReturn` принимает только точный внутренний `/courses/<slug>`; external, protocol-relative, traversal, encoded slash/backslash, query/hash, несколько returnTo отклоняются в `/`. Login использует replace, не создавая возвратную login-петлю. Обычный вход без returnTo сохраняет прежний домашний destination.

Закрытые строки — ссылки с локализованным описанием блокировки; Enter активирует, Space ведёт себя как у обычной ссылки. Панель `#course-access` фокусируема и имеет accessible heading; inherited token focus outline сохранён. Без новой модальной системы или копии заявки. Backend остаётся окончательной проверкой: pending/чужой курс не открывает lesson content.

## Реальная браузерная QA

Установленный **Firefox 143.0.3**, настоящий React/Vite + Django API. Управление через WebDriver BiDi, без установки browser/tooling/packages. Адреса стенда: frontend `127.0.0.1:5290`, API `127.0.0.1:8290`; данные и настройки в `/tmp/ai-f0-20261210-qtsy4z1t/`. Это не production и не owner's рабочая сессия.

- **26 critical assertions PASS**: один курс, RU/KK/EN search/empty/reset, locked keyboard navigation и Back, fragment removal, mismatch/password-validator retention, reset confirmation/focus, вход новым паролем, access/pending, used-token denial, enrolled lesson. Известный/неизвестный email показали одинаковое UI-подтверждение; письмо читалось из private locmem QA artifact, не из реального inbox.
- **6 multiple-course search/reset assertions PASS**, private draft исключён.
- **300/300 layout states PASS**: каталог, Login, Forgot, Reset, course detail × 1440/1024/768/390/320 × RU/KK/EN × light/dark × root 100/200%. Проверены document overflow, отсутствие новых raw i18n keys, labels полей. Это root text resizing, **не новый native browser zoom audit**.
- **2 safe-return/Back assertions PASS** после реального входа; **4 reduced-motion assertions PASS** в отдельном Firefox-профиле, включая matchMedia, 320/root200, keyboard return и locked login navigation.
- Итоговые critical/return/reduced browser traces: 0 page JS errors, 0 обращений к посторонним HTTP origins в подписанных test contexts. Системные Firefox SWGL/telemetry сообщения не выдаются за JS-ошибки приложения.

**UI/API разграничение:** email request, reset, login, заявка, закрытая строка и открытие lesson выполнены через UI. Одобрение synthetic заявки администратором и дополнительные unauthorized/cross-course probes — через настоящий изолированный API, не через admin UI. Второй synthetic public course и токен для layout формы подготовлены fixture-скриптом только в QA. Прогресс уроков не изменялся.

В начальном браузерном проходе подтверждены две ошибки фокуса: BODY после удаления reset-формы и BODY после native hash navigation. Исправлены фокусом status/invalid panel и `tabIndex=-1` на фактической access fragment target; повторный Firefox-прогон PASS. В drivers также исправлены отдельная syntax error API probe и отсутствие ожидания login-form; это ошибки QA-скриптов, не приложение. Все 300 layouts были завершены до второго driver interruption; return-flow затем отдельно завершён с exit 0.

Скриншоты и обезличенные результаты: [evidence/f0/](evidence/f0/). Все аккаунты/курсы на них синтетические. Не копируются mailbox, credentials, reset-links, browser profiles, SQLite, raw request bodies или private logs.

### Доступность и ограничения

Нативные labels/autocomplete/required, pending disabled fields/button, live-status вне busy-form, безопасные локализованные errors, duplicate lock, cancellation и focus recovery проверены. Визуально просмотрены narrow KK/root200 light/dark и desktop confirmation; новая дизайн-система/анимации не вводились. Screen reader, production SMTP, Chromium и новый native zoom прогон не заявляются. Это focused F0, не повтор полного D6–D8 E2E.

## Автоматические проверки

Node/npm взяты из существующего NVM (`v24.21.0`), Django — `.venv/bin/python`. Новые зависимости не установлены. В командах ниже `QA=/tmp/ai-f0-20261210-qtsy4z1t`; test settings используют `:memory:` для Django test DB и временные media roots.

```bash
cd frontend
node --test --test-isolation=none tests/password-recovery.test.mjs tests/auth-design.test.mjs tests/session-isolation.test.mjs tests/course-detail.test.mjs tests/public-catalog.test.mjs
node --test --test-isolation=none tests/*.test.mjs
npm run lint
npm run build -- --outDir /tmp/ai-f0-20261210-qtsy4z1t/production-build --emptyOutDir
```

Focused **143 PASS**, полный frontend **655 PASS, 0 FAIL, 0 SKIP**. Дополнительный финальный повтор focused без `public-catalog.test.mjs`: 124 PASS. Первый полный sandbox-прогон: 651 PASS/2 FAIL из-за `fc-query EPERM`; вне sandbox с теми же assertions — 653 PASS, затем итоговый прогон с двумя focus regressions — 655 PASS. Assertions не ослаблялись. Lint PASS, 0 warnings; production build PASS, 14.34 s. Main chunk 510.36 kB/gzip 152.21 kB; прежнее предупреждение >500 kB остаётся, лимиты не повышались.

```bash
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH="$QA:$PWD" DJANGO_SETTINGS_MODULE=test_settings \
  .venv/bin/python manage.py test users.test_password_reset users.tests \
  courses.test_f0_access courses.test_course_cache courses.tests \
  progress.test_enrollment_requests --noinput --verbosity 1
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH="$QA:$PWD" DJANGO_SETTINGS_MODULE=test_settings \
  .venv/bin/python manage.py check
git diff --check
git diff --cached --check
```

Django **91 PASS, 0 FAIL** (включая 41 recovery test и 5 synthetic access tests), system check 0 issues. Тест concurrent reset использует детерминированное interleaving/CAS, не выдаётся за threaded production load-test. Whitespace PASS; Git index пуст.

Независимые native `frontend_reviewer` и `security_reviewer` выполняли read-only review; timing blocker исправлен и повторно проверен. Финальный frontend spot review без блокеров. Их статические выводы не выдаются за их собственные browser/test runs. Backend/frontend workers реализовали ограниченные файлы; основной агент выполнил интеграцию и QA.

## Точный список исходников и документации F0

Изменены существующие:

```text
frontend/src/App.jsx
frontend/src/api.js
frontend/src/components/AuthLayout.css
frontend/src/components/CourseCurriculum.css
frontend/src/components/CourseCurriculum.jsx
frontend/src/components/CourseEnrollment.jsx
frontend/src/i18n/locales/en.json
frontend/src/i18n/locales/kk.json
frontend/src/i18n/locales/ru.json
frontend/src/pages/CourseDetail.jsx
frontend/src/pages/Login.jsx
frontend/tests/course-detail.test.mjs
users/urls.py
docs/project-memory/CURRENT_STATE.md
docs/project-memory/ROADMAP.md
```

Добавлены:

```text
courses/test_f0_access.py
frontend/src/pages/ForgotPassword.jsx
frontend/src/pages/ResetPassword.jsx
frontend/src/utils/authNavigation.js
frontend/src/utils/passwordRecovery.js
frontend/tests/password-recovery.test.mjs
users/password_reset.py
users/test_password_reset.py
docs/ux/F0_VICE_RECTOR_FEEDBACK.md
```

Дополнительные evidence PNG/JSON перечислены в `evidence/f0/README.md`. `config/settings.py` остаётся прежней локальной модификацией, **не является изменением F0**. AGENTS, DESIGN, Impeccable sidecar, зависимости, исторический checkpoint manifest и существующие excluded QA/production материалы не редактировались. Impeccable использован для scoped hardening и визуальной проверки; обнаруженный ранее sidecar/context drift оставлен отдельной задачей, doctor/repair не запускались.

## Сохранность и дальнейшие действия

- Исходный snapshot охватывает 11700 существовавших regular files: Git-visible файлы и явно включённые SQLite/settings. Проверка hashes обнаруживает только перечисленные исходники/документацию F0; прежние untracked файлы не удалены и не переписаны. Это не новая полная hash-инвентаризация всех ignored media.
- Финальная повторная сверка: 0 missing, ровно 15 разрешённых existing-file changes (13 исходников/тестов +2 project-memory). Все Git ref OIDs, включая master/release, и HEAD прежние, индекс пуст. Новые F0 regular files сверены с явным списком; targeted secret/private-artifact scan пройден. Небезопасные mail/credential/DB artifacts в evidence не включены.
- SHA-256 рабочей SQLite: `08c1a5333e96a28a5ffae7290666dedcf2a417c9a20042937cb0ed0292566491`; local settings: `51f5bee5eab4ae1202fe5dbd813e3d22de43389bf228f71a85d51f748c1f3bac`. Сверяются до/после; integrity/FK и Course8/10 flags читаются read-only.
- Собственные QA-процессы остановлены; порты 5290, 8290, 9495 и 9496 закрыты. Временные материалы сохранены, удаления пользовательских файлов нет.
- F0 ожидает review владельца. Production password recovery не объявляется готовым до отдельной проверки mail/origin/rate-limit/queue эксплуатации.
- Требование **второго публичного курса** остаётся в F1 (Course 10 content/readiness audit) и F4 (явное разрешение публикации + catalog check). Готовность Course 10 здесь не предполагается; его публикация не разрешена F0. Нет placeholder/дубликата курса.
- F1–F7 сохранены. Certificates, deployment, live mail test и Impeccable sidecar-sync требуют своих задач; F0 к ним автоматически не переходит.
