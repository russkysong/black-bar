#!/bin/bash
# Double-click this file in Finder to launch Black-Bar.
# It builds the UI once if needed, opens your browser, and runs the local server.
# Close the Terminal window (or press Ctrl-C) to stop.

cd "$(dirname "$0")" || exit 1

# Build the React UI once if it isn't built yet.
if [ ! -f frontend/dist/index.html ]; then
  echo "Building the review UI (one-time, ~1 min)…"
  (cd frontend && npm install && npm run build)
fi

echo "Starting Black-Bar at http://127.0.0.1:8000  —  close this window to stop."
PYTHONPATH=src .venv/bin/python -m redactor.cli serve --open
