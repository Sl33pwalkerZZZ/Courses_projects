# A1 worker — isolated pilot operations

2026-12-22. Не запускать с рабочей SQLite и не менять local settings.
No live inference headroom:9/9 attempts used. Следующие команды **не выполняют live**.

## Воспроизводимое изолированное окружение

```bash
# Только новый каталог, не рабочая БД и не копия learner data.
a1_qa_root=$(mktemp -d /tmp/ai-courses-agent-qa-XXXXXX)
mkdir -- "$a1_qa_root/private" "$a1_qa_root/public"
export AGENT_ISOLATED_ROOT="$a1_qa_root"
export DJANGO_SETTINGS_MODULE=agent_core.qa_settings
# До любой записи убедиться, что все пути внутри a1_qa_root.
.venv/bin/python -B -c "from django.conf import settings; print(settings.DATABASES, settings.MEDIA_ROOT, settings.PUBLIC_MEDIA_ROOT)"
.venv/bin/python -B manage.py migrate
.venv/bin/python -B manage.py check
.venv/bin/python -B manage.py runserver 127.0.0.1:8291 --noreload
# В отдельной оболочке с теми же двумя переменными:
.venv/bin/python -B manage.py agent_worker --once
```

Runtime default off в overlay, on только в QA settings; live default off в обоих.
Без отдельно разрешённого provider budget worker завершит run как agent_live_disabled.
Нет hidden retry или фоновых threads в HTTP requests. Credentials только existing
allowlisted memory loader; никогда не писать их в URL/CLI/logs/docs.
Для повторяемого QA используются инъекции mock provider/budget в `process_one`
из тестового процесса, явно маркированные mocked. Не выдавать их за live.

## API

Authenticated JWT, без credentials в URL:
- POST/GET `/api/agents/runs/`: goal,profile,idempotency_key UUID / recent10;
- GET `/api/agents/runs/{uuid}/`: current owner-only state/result;
- GET `/api/agents/runs/{uuid}/events/?after=0`: up to16, next sequence;
- POST `/api/agents/runs/{uuid}/cancel/`: queued terminal / running cancel requested.

Повтор UUID+samepayload возвращает существующий run; differentpayload409.
One active run/owner;5new/hour. Ошибки4xx/5xx не означают пустую историю.
Student/author не получают чужие runs, включая admin-by-role без ownership.

## Worker и восстановление

Один `agent_worker` процесс поддержан. Без `--once` idle poll1sec.
flock на stable external worker.lock удерживается всё время; duplicate worker fails.
Run claims/emit/finish — короткие SQLite transactions, CAS lease UUID и expiration.
Во время provider I/O SQLite write transaction не открыта (TransactionTestCase PASS).
Provider deadline20sec, request incl price30sec, entire run60sec; lease90sec.
Heartbeat не нужен для bounded60sec single-worker pilot; несколько workers не поддержаны.
SIGINT/SIGTERM → controlled worker_interrupted; stale run после lease expiry → failed,
не requeued. Stale token не может emit/finish. Не обещается exactly-once inference.

Budget JSON отдельным flock и atomic replace/fsync резервирует ceiling до network.
UNKNOWN outcome остаётся pending. **Не сбрасывать ledger, не refund uncertain usage,
не использовать legacy recovery для нового отказа**. Известная одноразовая recovery
привязана к exact первому ledger/evidence и owner2026-12-22, не provider attestation.
Новый external retry требует явного решения по uncertainty/accounting и новому бюджету.
Cancel не обещает отмену оплаты уже отправленного HTTP; новые tools/results подавляются.

## Production follow-up

Нет production activation/migrate/deploy в A1. До rollout: отдельные external data
approval/retention/budget policies, настройка app/URL с approved production settings,
PostgreSQL перед concurrency, durable worker supervision, shared quota policy и
операционная очистка owner data по отдельно одобренной процедуре. No auto cleanup.
A2 не реализован. F1/SMTP/publication/certificates остаются отдельными задачами.

## Воспроизводимый MOCK и checkpoint

Из чистого clone используйте `scripts/agent_demo/launch.py`, инструкции в
[README](../../README.md#воспроизводимый-isolated-agent-demo-без-расходов).
Он создаёт новый внешний root, свежий signing key, synthetic fixtures и явно
маркирует MOCK. Запускает реальный worker с injected mock provider/budget, без ledger.
Обычный `agent_worker` выше без live authorization заканчивает run ошибкой
`agent_live_disabled`; это не неисправность и не разрешение включать live.
Mutable live ledger/lock не поставляются в Git. Не создавать новый ledger вместо
исчерпанного9/9. Сохранить старый ledger в приватном recovery backup до будущих решений.
