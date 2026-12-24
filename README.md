# AI Courses

Веб-платформа практического обучения применению ИИ. Студент изучает курсы,
смотрит защищённые материалы, проходит тесты и сдаёт работы; преподаватель
создаёт контент и проверяет работы в Instructor Studio; администратор рассматривает
заявки на публикацию. Интерфейс: русский, казахский и английский, светлая/тёмная
темы Obsidian / Frost / Aqua.

Это checkpoint существующего LMS, **изолированного read-only A1 Agent Core pilot** и
**Course Generator MVP** (личные программы и черновики курсов с ИИ, только по явному включению).
Это не объявление production readiness. Course 10 остаётся черновиком; публикация,
сертификаты и deployment требуют отдельных решений владельца.

## Реализованные возможности

- Каталог и программа курса, JWT-вход/refresh, защита от ответов предыдущей сессии.
- Зачисление и заявки с рассмотрением; неопубликованный курс доступен только
  предусмотренным сервером ролям и зачисленным студентам.
- Уроки с разделами, изображениями, аудио, видео, Range/перемоткой и WebVTT.
  Закрытые файлы не раздаются как общедоступная директория.
- Явное завершение уроков отдельно от результата теста; Profile с курсами,
  прогрессом, активностью, заявками и независимыми состояниями ошибок.
- Тесты с порогом и историей попыток; текстовые/файловые работы, повторные версии,
  feedback, instructor review и существующая четырёхкритериальная рубрика.
- Studio: метаданные, программа, разделы/заголовки, размещение вложений,
  задания/тесты, review, preview и заявка на публикацию. Несохранённые правки защищены.
- Сертификатная eligibility, подтверждение имени и защищённые PDF ранее выданных
  документов существуют. **Новая выдача отключена** в базовой конфигурации.
  Public verification и QR требуют отдельно настроенного доверенного origin.
- Встроенный AI Guide объясняет разрешённый текущий урок через Groq; это stateless
  помощник, а не генератор официальных оценок или ответов итогового теста.

## Структура и технологии

Backend — Python 3.13, Django 6.1, DRF 3.18, SimpleJWT; SQLite в development/pilot.
Frontend — React 19, Vite 8, React Router, i18next, Motion. Зависимости перечислены
в `requirements.txt` и `frontend/package-lock.json`. PostgreSQL/multi-worker rollout
ещё не реализован. Remotion-проекты находятся в `video-production/`; их собственные
зависимости не нужны для запуска LMS.

| Каталог | Назначение |
|---|---|
| `users/` | роли, JWT, профиль, восстановление пароля и certificate name |
| `courses/` | курс/модуль/урок, канонические импорты, ACL, protected media, AI Guide |
| `progress/` | зачисление/заявки, независимый progress, отправки и защищённые файлы |
| `quizzes/` | вопросы/варианты, попытки и детерминированный подсчёт |
| `reviews/` | отзывы о доступных опубликованных курсах |
| `certificates/` | eligibility, issued records, owner PDF, verification policy |
| `studio/` | авторский workspace и существующие review/publication services |
| `agent_core/` | opt-in A1 runtime, tools, provider, worker, runs/events и тесты |
| `config/` | development/production settings и отдельный isolated agent overlay |
| `frontend/src/pages/` | каталог, курс, LessonView, Profile, auth, Instructor Studio, Agent Activity |
| `frontend/src/components/learning/` | material/player/sidebar/quiz/assignment/AI Guide |
| `docs/` | архитектура, решения, roadmap, QA и ограничения |

JWT передаётся API через Authorization; native playback использует короткоживущие
отзываемые grants с изоляцией cookie каждого grant, в том числе одного вложения.
Private/public media roots разделены; production ingress должен проксировать `/api`
на том же origin. `media/`, базы и production MP4/аудио не входят в source checkpoint:
чистый clone не содержит локального учебного каталога или пользовательских данных.
Канонические JSON/импортеры — исходники, а не автоматически применяемые миграции.

## Генератор курсов на основном сайте

Доступен администраторам и преподавателям: «Студия преподавателя» → «Курсы с ИИ». Ученики и гости его не видят.
Подключается один раз на каждом компьютере или сервере, после обновления кода:

```bash
python manage.py generator setup      # копия базы в .local-course-backups/, новые таблицы, источники
python manage.py generator authorize --name "Иванов, 24.12.2026" --usd 5 --requests 1000
```

Затем перезапустите сайт через `./run.sh` или `.\run.ps1`: они запускают и обработчик генерации (`manage.py agent_worker`).
Если запускать только `runserver`, задания останутся в очереди.

- `generator status` — расход; `generator off` и `on` — выключатель (нужен перезапуск); `generator index` — обновить поиск.
- `--usd-per-day` — лимит на одного человека за 24 часа, по умолчанию $2. Общий лимит не больше $5 на одно разрешение.
- Разрешение, индекс поиска и блокировка лежат в `.local-generator/` (не в Git). Другой каталог: переменная `GENERATOR_ROOT`.
- Ключи те же, что для стенда ниже. Открыть ученикам: `AGENT_STAFF_ONLY` в `config/generator.py`.

## Course Generator MVP (отдельный стенд)

Запускается отдельно от обычной LMS, на своей БД. Состояние и доказательства:
[журнал исполнения](docs/architecture/COURSE_GENERATOR_MVP_EXECUTION.md).

- **Студент** (`/learn`): цель → готовые курсы из каталога → личная программа по источникам → правка и
  подтверждение → занятия с вопросами и практикой → Tutor.
- **Преподаватель** (`/instructor/ai`): тема, аудитория, число занятий → программа → полные черновики →
  правка → перенос в Studio как обычный неопубликованный курс.
- Агент не публикует курсы, не ставит оценок, не выдаёт сертификаты и не видит файлы, экран или видео.

### Три способа запуска

| Что нужно | Linux, macOS, Git Bash | Windows PowerShell |
|---|---|---|
| Обычная LMS | `./run.sh` | `.\run.ps1` |
| MVP без языковой модели (MOCK) | `./run.sh mvp` | `.\run.ps1 mvp` |
| MVP с настоящей моделью (LIVE) | `./run.sh mvp --live` | `.\run.ps1 mvp --live` |

После установки из раздела «Запуск из чистого clone» сначала быстрая проверка, затем запуск:

```bash
./run.sh mvp check     # короткий сценарий целиком, без сети и расходов
./run.sh mvp           # http://127.0.0.1:5291/, остановка: Ctrl+C
./run.sh mvp status    # что запущено и сколько потрачено
./run.sh mvp stop      # остановка из другого терминала
```

Пользователи: `demo_student` и `demo_instructor`. Пароль создаётся при первом запуске и лежит только в
`~/.ai-courses-mvp/demo-config.json`. Другой каталог: `--root <путь вне репозитория>`.
Если Windows не разрешает `run.ps1`: `powershell -ExecutionPolicy Bypass -File run.ps1 mvp`.

**MOCK** собирает занятия по правилам из проверенных конспектов (темы: Python и Blender). Он показывает работу
системы, но не качество модели.

**LIVE** тратит деньги, поэтому требует явного лимита. Ключи хранятся в локальном `.env`:

- `OPENAI_API_KEY` — программы и занятия, модель `gpt-5.4`. Указывать модель в `.env` не нужно.
- `GROQ_API_KEY` — чаты: помощник и Tutor.
- `YOUTUBE_API_KEY` — видео в занятиях; необязателен, бесплатен (100 поисков в день). Google Cloud Console → новый проект →
  включить «YouTube Data API v3» → Credentials → API key, ограничить ключ этим API. Без ключа занятия выходят без видео.
- `TAVILY_API_KEY` — нужен, только если вместо своего поиска включён Tavily.

Модель генерации задаёт `AGENT_GENERATION_MODEL` в `config/mvp_runtime.py`. Другую модель можно
выбрать при выдаче лимита: `authorize ... --model gpt-4.1-mini` (дешевле и слабее, OpenAI отключит её 14 января
2027 года) или `--model openai/gpt-oss-120b` (Groq).

```bash
./run.sh mvp authorize --name "Иванов, 24.12.2026" --usd 1 --requests 60 --web-search
./run.sh mvp --live
```

Веб-поиск свой, ключ и оплата не нужны. Он ищет в официальной документации Python, Blender, Unity, Unreal Engine,
Roblox и HTML/CSS/JavaScript (MDN). Остальные темы ищутся в Википедии и Викиучебнике.
Каталог страниц хранится в `search-index.sqlite3` в папке стенда. Первый запуск LIVE с `--web-search` собирает его
за 1–2 минуты, затем каталог обновляется при запуске, если он старше 30 дней. Обновить вручную или по расписанию на сервере:

```bash
./run.sh mvp index
```

В форме преподавателя (`/instructor/ai`) оставьте веб-источники выбранными.
Вернуть Tavily: ключ из [кабинета](https://app.tavily.com/) в `.env` и переменная `LEARNING_SEARCH_PROVIDER=tavily` при запуске.

Для локального теста без почасовой квоты генерации курса и ограничения в два веб-поиска
за один запуск агента запустите MVP так:

```bash
MVP_COURSE_TEST_NO_QUOTAS=1 ./run.sh mvp --live
```

Обычный запуск вернёт обе квоты. Бюджет и число запросов к моделям, общие границы длительности и числа шагов агента продолжают действовать.
При исчерпании бюджета или разрешённого числа запросов новые запросы к модели блокируются.
LIVE проверен 23.12.2026 на малой выборке без веб-поиска: программа, занятия, Tutor и курс из 2 занятий
(53 запроса, $0.04). Результаты и ограничения — в журнале исполнения.

## A1: что существует, а что только запланировано

`/agents` — authenticated Agent Activity. Backend подключается **только opt-in**
через isolated settings; обычный `config.settings` не включает Agent Core API.
Страница сама по себе не активирует backend или платные вызовы.

- Профиль **Architect**: `search_published_courses`, `get_my_learning_context`.
- Профиль **Tutor**: те же tools плюс `read_authorized_lesson_excerpt` с lesson ACL.
- Tools закрыты server allowlist, аргументы валидируются; нет shell, произвольных
  URL, записи в LMS, оценивания, экспорта answer keys или чужих работ.
- `AgentSession`, `AgentRun`, `AgentEvent`: owner-only persistence и безопасные
  последовательные события; события не являются скрытым reasoning модели.
- POST run использует UUID idempotency key, проверку совпадения payload,
  один активный run на владельца и ограничение новых runs.
- Один отдельный POSIX worker: короткие SQLite transactions, lease/fencing,
  singleton lock, bounded model/tool loop, cancellation и обработка stale runs.
  Прерывание не запускает платный retry; exactly-once billing не обещается.
- UI делает последовательный incremental polling с backoff, abort и session fences;
  после обновления восстанавливает runs/events. Cancel не гарантирует возврат оплаты
  уже отправленного внешнего запроса.
- Live accounting резервирует верхнюю стоимость до запроса и сохраняет unknown
  outcome. **Исторический лимит 9/9 запросов исчерпан. Новых live calls не выполнять.**
  Operational ledger и lock остаются локально/в приватном backup, не в Git.
  Их отсутствие в clone НЕ даёт нового разрешения на расходы. Не запускать
  `agent_core.live_proof` и не создавать новый live ledger для обхода лимита.

Исторический A1 live proof использовал реальную Groq-модель: 8 успешных calls и
один 403 с неизвестным фактическим usage, полный резерв которого сохранён.
Нынешний воспроизводимый **MOCK demo** использует детерминированный provider,
реальные API/worker/tools/SQLite/events, но **не Groq** и не доказывает качество модели.
Минимальные версии A2–A7 теперь есть в Course Generator MVP; полный объём A2–A10
остаётся планом: [единый roadmap](docs/project-memory/ROADMAP.md).

## Запуск из чистого clone

Нужны Git, Python 3.13 с venv (MVP проверен и на 3.12), Node 24 и npm.
На Windows вместо `.venv/bin/python` используйте `.venv\Scripts\python.exe`. Системные шрифтовые тесты используют
`fc-query` (fontconfig). Ниже установка исходников, не импорт production данных:

```bash
git clone --branch design/d6-learning-profile git@github.com:Sl33pwalkerZZZ/Courses_projects.git
cd Courses_projects
python3.13 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
cd frontend
npm ci
cd ..
```

Предпочтительный безопасный первый запуск — isolated MOCK ниже: миграции и seed
выполняются только после проверки внешнего каталога. Рабочую SQLite не копировать.

### Обычный локальный LMS и `run.sh`

Без аргументов скрипт **только** активирует существующий `.venv`, запускает Django runserver и
`npm run dev`, ждёт процессы и завершает свои jobs при выходе. Он **не** устанавливает
зависимости, не применяет миграции, не импортирует курсы, не запускает agent worker,
не настраивает API и не является production supervisor.

```bash
# Без live AI Guide даже при наличии локального .env:
GROQ_API_KEY='' ./run.sh
```

Стандартные адреса: Django `127.0.0.1:8000`, Vite `localhost:5173`.
Vite без strictPort может выбрать другой свободный порт. Нужны заранее подготовленная
локальная БД/медиа и разрешённая отдельно инициализация: не запускать `migrate`
вслепую над существующим `db.sqlite3`. Без пустого `GROQ_API_KEY` Guide может взять
ключ из локального `.env` и сделать платный запрос по действию пользователя.
Agent runtime/live по умолчанию выключены и обычный старт их не включает.

### Настройки (только placeholders)

```dotenv
DJANGO_ENV=development
DJANGO_DEBUG=true
DJANGO_SECRET_KEY=<fresh-private-random-key-at-least-50-characters>
GROQ_API_KEY=
GROQ_MODEL=openai/gpt-oss-20b
VITE_API_URL=/api
```

Это пример, не готовый secret. Django читает основные значения из **process environment**;
не считать `.env` универсальным loader. Только Guide читает два allowlisted Groq-поля
из root `.env`; Vite использует свою envDir. Default API без VITE_API_URL —8000/api.
Для production существуют `config/production.py`, `DJANGO_ALLOWED_HOSTS`, точные HTTPS
CORS/CSRF origins, абсолютные `SQLITE_PATH`, `DJANGO_MEDIA_ROOT`,
`DJANGO_PUBLIC_MEDIA_ROOT`, `DJANGO_STATIC_ROOT` и SMTP env. Их настройка/проверка
не выполнена этим checkpoint; секреты никогда не включать в Git.

## Воспроизводимый isolated agent-demo (без расходов)

Это тот же launcher, который вызывает `./run.sh mvp`; ниже прямые команды.

```bash
export PATH="/path/to/existing/node/bin:$PATH"  # только если node отсутствует в PATH
agent_demo_root=$(mktemp -d /tmp/ai-courses-mock-XXXXXX)
.venv/bin/python -B scripts/agent_demo/launch.py init --root "$agent_demo_root"
.venv/bin/python -B scripts/agent_demo/launch.py check --root "$agent_demo_root"
.venv/bin/python -B scripts/agent_demo/launch.py start --root "$agent_demo_root"
```

`init` требует новый пустой каталог mode700 вне clone, генерирует отдельный secret,
мигрирует отдельную SQLite, создаёт только synthetic demo_student/demo_instructor,
курс и progress. Пароль лежит **только** в приватном `demo-config.json` внутри root;
он не зафиксирован в исходниках. Вход: `http://127.0.0.1:5291/login`,
Activity: `http://127.0.0.1:5291/agents`. Порты меняются `--api-port`/`--web-port`.
Действуют реальные role/owner ACL; ответы и banner явно помечены MOCK.

Architect: «Помоги составить план изучения моего курса».
Tutor: «Объясни мой первый урок». `demo-error` даёт контролируемую ошибку provider.
Проверьте cancel сразу после запуска, history, reload и повторный вход.
Runs не записывают official progress. Ограничения quota сохраняются; `check`
создаёт несколько synthetic runs, поэтому не выполнять его многократно в одном root.

Остановка: Ctrl-C в терминале launcher либо TERM **его** PID. Он завершает только
свои дочерние web/worker/Vite процессы. Перезапуск: та же команда `start` с тем же
root. Ничего автоматически не удаляется. Каталог, созданный до Course Generator MVP,
не переиспользуйте: возьмите новый пустой root. После прерванной первоначальной инициализации
используйте новый пустой root, не пытайтесь сбрасывать частичную БД.
Network guard — дополнительная защита Python QA, не системная sandbox и не production
supervisor. Не открывайте demo в общедоступной сети.

## Проверки

```bash
# Отдельный свежий root; init проверяет resolved paths до любых записей.
qa_root=$(mktemp -d /tmp/ai-courses-tests-XXXXXX)
.venv/bin/python -B scripts/agent_demo/launch.py init --root "$qa_root"
export AGENT_ISOLATED_ROOT="$qa_root"
export DJANGO_SETTINGS_MODULE=scripts.agent_demo.settings
# Используйте секрет из собственного demo-config через приватное окружение,
# не публикуйте его. Для тестов допустим отдельно сгенерированный случайный ключ:
export DJANGO_SECRET_KEY=$(.venv/bin/python -c 'import secrets;print(secrets.token_urlsafe(64))')
export GROQ_API_KEY=''
.venv/bin/python -B manage.py test agent_core.tests courses.test_ai_guide users.test_password_reset --noinput
.venv/bin/python -B manage.py check
.venv/bin/python -B manage.py makemigrations --check --dry-run
cd frontend
node --test --test-isolation=none tests/*.test.mjs
npm run lint
npm run build
cd ..
git diff --check
```

Тесты Course Generator MVP запускаются со своей конфигурацией в том же окружении:

```bash
DJANGO_SETTINGS_MODULE=learning.qa_settings .venv/bin/python -B manage.py test learning.tests --noinput
```

Тесты используют synthetic fixtures и отдельную test SQLite/media. Не подменять эти
настройки рабочими. Свежие результаты checkpoint и ограничения воспроизводимости:
[A1_CHECKPOINT_RELEASE](docs/architecture/A1_CHECKPOINT_RELEASE.md).

## Production gates и дальнейшая работа

F1 content/media audit и F2 certificate decision не завершены. До выпуска нужны
SMTP с подтверждённой доставкой и устойчивой очередью/shared limiter, trusted origins,
HTTPS/ingress, private storage, persistent DB, backup/restore, observability,
data-processing/retention consent, отдельный budget и supervision worker.
Сертификаты нельзя включать только потому, что PDF-тесты проходят.
Требуется отдельная авторизация публикации Course 10 и deployment. Master не
перезаписывается данным checkpoint; объединение веток рассматривается отдельно.

- [Project memory / текущий статус](docs/project-memory/CURRENT_STATE.md)
- [Roadmap с gates к 28 декабря и далее](docs/project-memory/ROADMAP.md)
- [Course Generator MVP: журнал исполнения](docs/architecture/COURSE_GENERATOR_MVP_EXECUTION.md)
- [A0 архитектура](docs/architecture/A0_AI_COURSES_2_ARCHITECTURE.md)
- [Agent Core contracts](docs/architecture/AGENT_CORE.md)
- [Learning Protocol](docs/architecture/LEARNING_PROTOCOL_V1.md)
- [Threat model](docs/architecture/AI_THREAT_MODEL.md)
- [A1 implementation](docs/architecture/A1_AGENT_CORE_IMPLEMENTATION.md)
- [A1 исторический integrated QA](docs/architecture/A1_INTEGRATED_QA.md)
- [Worker operations](docs/architecture/A1_WORKER_OPERATIONS.md)
- [Design system](DESIGN.md)
