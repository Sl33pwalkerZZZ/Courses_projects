# AI Courses 2.0 — threat model baseline

2026-12-21 / A1.0. Проект защит, не утверждение об их реализации.
Existing controls и границы: [A0](A0_AI_COURSES_2_ARCHITECTURE.md).

## Trust boundaries

Browser → JWT API → actor-owned run → worker → provider → validated tool request →
server policy → scoped data/service. Модель, web results, retrieved документы,
student uploads и пользовательский prompt — недоверенные данные. System prompt
сам по себе не является authorization boundary.

| Угроза | Обязательная защита / acceptance |
|---|---|
| Prompt injection и tool escalation | Closed registry, schema validation, server capabilities; forbidden tool/extra actor ID отклоняются до handler |
| IDOR / cross-account leakage | Проверять owner/role/course access на каждом tool/poll/cancel; account switch отменяет UI и подавляет поздние результаты |
| Hidden course/answer key extraction | ACL filtering до retrieval и prompt; allowlisted поля; запрет raw quiz attempts/review records; admin token не переносится в tool |
| Избыточная внешняя обработка | Доступ пользователя не равен consent; только approved scope, bounded excerpts, provenance и retention; initial proof synthetic only |
| SSRF / secret exfiltration | Нет универсального HTTP tool; server source registry; allowlist schemes, DNS/IP/redirect/egress limits, private/loopback/metadata deny; нет cookies/credentials в fetch |
| Loop/cost denial | Независимые iteration/time/token/cost/concurrency quotas; резервирование бюджета до следующего запроса; capped errors/retries |
| Replay / double effect | Owner-scoped idempotency, lease fencing и atomic receipt; fail closed при unknown external result; не обещать exactly-once billing |
| Stale approval | Exact actor/action/revision/hash/expiry, single-use и повторная проверка permissions внутри transaction |
| XSS / code execution | Typed React templates, escaped code/plain text; no eval/shell/arbitrary SQL/generated executable HTML/JS/SVG |
| Недостоверная оценка | Formative и official progress разделены; existing quiz/review/certificate services — единственная официальная authority |
| Logging / cache disclosure | Private/no-store personalized endpoints; safe events без raw credentials, prompts, learner answers и provider bodies; bounded retention |
| Forged media evidence | Screenshot feedback ограничено видимой информацией, не доказательство всего проекта/просмотренного видео; vision capability отдельно |

## Существующие защиты — сохранить

`courses/permissions.py` проверяет current access, а `courses/video.py` обеспечивает
per-grant path/cookie isolation, TTL/revoke и Range. `frontend/src/api.js` и authSession
отсекают stale session responses. Studio сохраняет role/owner/review boundaries;
`progress/submission_files.py` проверяет count/size/формат и protected delivery.
Это не универсальный malware scanner, не sandbox исполнения uploads и не blanket
permission передавать файлы провайдеру. Новая система не должна расширять эти права.

## Известные отдельные F6 вопросы

- В F0 reset delivery queue best-effort/process-local; общий limiter/durability/SMTP
  требуют production решения. Reset не отзывает автоматически все прежние JWT.
- У ряда существующих personal APIs нет явного private/no-store: static risk,
  не доказанный cache leak; новые Agent endpoints обязаны получить cache policy.
- SQLite SELECT FOR UPDATE не даёт ожидаемых row locks; unique/CAS нужны отдельно.
- Playback cleanup failure оставляет grant до TTL; это не основание отключать cleanup
  или включать JWT/grant secrets в URL.

A1.0 не исправляет эти пункты и не меняет настройки. Перед production — отдельный
security review, safe logs, data retention/processor policy, backup/restore и limits.

## Минимальная security matrix будущих стадий

Unknown tool/invalid JSON/extra fields; unauthorized course; user A→B; revoked access;
stale lease; cancellation; duplicate request; tool timeout/provider failure; budget
exhaustion; attempted prompt injection; cache headers; safe sanitized event payloads.
Никакие mutating tests не направлять на рабочую SQLite или реальные аккаунты.

## Course Generator MVP — 2026-12-23

Реализовано и покрыто тестами `learning/tests`: доступ только владельца, роль преподавателя для черновиков курсов,
закрытые схемы, нераскрытие ключей ответов студенту и Tutor, подтверждение точной версии, один перенос на черновик,
чтение только разрешённых HTTPS-доменов с проверкой публичного адреса и без перенаправлений, источники как данные,
а не инструкции, предварительный резерв бюджета, отказ позднего результата после отмены.
Остаточные риски: качество и фактическая точность модели, один worker, отсутствие независимого security review.
