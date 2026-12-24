#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

# Without arguments: the LMS with the staff AI course generator, if it is authorized. "mvp" runs the isolated AI course generator:
#   ./run.sh mvp            MOCK, no paid requests
#   ./run.sh mvp --live     LIVE, only after "./run.sh mvp authorize ..."
#   ./run.sh mvp index      refresh the documentation search index, no paid requests
#   ./run.sh mvp check|status|stop|authorize [options]
if [[ "${1:-}" == "mvp" ]]; then
  shift
  ACTION=start
  if [[ "${1:-}" =~ ^[a-z]+$ ]]; then ACTION="$1"; shift; fi
  PYTHON="$ROOT_DIR/.venv/bin/python"
  [[ -x "$PYTHON" ]] || PYTHON="$ROOT_DIR/.venv/Scripts/python.exe"
  cd "$ROOT_DIR"
  exec "$PYTHON" scripts/agent_demo/launch.py "$ACTION" "$@"
elif [[ $# -gt 0 ]]; then
  echo "Неизвестная команда: $1. Доступно: ./run.sh или ./run.sh mvp [check|start|status|stop|authorize|index]" >&2
  exit 2
fi

cleanup() {
  echo "Останавливаю процессы..."
  jobs -p | xargs -r kill
}
trap cleanup EXIT INT TERM

# --- Backend (Django) ---
cd "$ROOT_DIR"
source .venv/bin/activate
python manage.py runserver &
python manage.py agent_worker &

# --- Frontend (Vite) ---
cd "$ROOT_DIR/frontend"
npm run dev &

wait
