# AI Courses

Веб-платформа практического обучения применению ИИ. Студент изучает курсы,
смотрит защищённые материалы, проходит тесты и сдаёт работы; преподаватель
создаёт контент и проверяет работы в Instructor Studio; администратор рассматривает
заявки на публикацию. Интерфейс: русский, казахский и английский, светлая/тёмная
темы Obsidian / Frost / Aqua.

Это checkpoint существующего LMS и **изолированного read-only A1 Agent Core pilot**.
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
A2 personal course generation, A3 learning engine, A4 adaptive Tutor и A5–A10
остаются планом: [единый roadmap](docs/project-memory/ROADMAP.md).

## Запуск из чистого clone

Нужны Git, Python 3.13 с venv, Node 24 и npm. Системные шрифтовые тесты используют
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

Скрипт **только** активирует существующий `.venv`, запускает Django runserver и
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
создаёт два synthetic runs, поэтому не выполнять его многократно в одном root.

Остановка: Ctrl-C в терминале launcher либо TERM **его** PID. Он завершает только
свои дочерние web/worker/Vite процессы. Перезапуск: та же команда `start` с тем же
root. Ничего автоматически не удаляется. После прерванной первоначальной инициализации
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
- [A0 архитектура](docs/architecture/A0_AI_COURSES_2_ARCHITECTURE.md)
- [Agent Core contracts](docs/architecture/AGENT_CORE.md)
- [Learning Protocol](docs/architecture/LEARNING_PROTOCOL_V1.md)
- [Threat model](docs/architecture/AI_THREAT_MODEL.md)
- [A1 implementation](docs/architecture/A1_AGENT_CORE_IMPLEMENTATION.md)
- [A1 исторический integrated QA](docs/architecture/A1_INTEGRATED_QA.md)
- [Worker operations](docs/architecture/A1_WORKER_OPERATIONS.md)
- [Design system](DESIGN.md)
