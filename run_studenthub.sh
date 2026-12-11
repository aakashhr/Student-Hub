#!/usr/bin/env bash
# StudentHub - start on macOS / Linux
cd "$(dirname "$0")"
[ -d .venv ] || python3 -m venv .venv
. .venv/bin/activate
pip install -q -r requirements.txt
( sleep 2; (open http://127.0.0.1:5080 2>/dev/null || xdg-open http://127.0.0.1:5080 2>/dev/null) ) &
python app.py
