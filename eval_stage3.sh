#!/usr/bin/env bash
# Zamknięcie etapu 3 po nocnych treningach:
#   1. run_stage3.py dokańcza przerwane treningi (wznawia z checkpointów) i uruchamia ewaluację
#      krzyżową: evaluate.py --cross -> results/cross_eval.csv, results/cross_summary.md
#   2. plot_stage3.py -> results/stage3/*.png, results/stage3/summary.md
# Można przerwać (Ctrl+C) i uruchomić ponownie – ukończone treningi są pomijane, ewaluacja
# krzyżowa liczy się od nowa (~20–30 min przy 10 procesach).
#
#   ./eval_stage3.sh                    # na pierwszym planie
#   nohup ./eval_stage3.sh >> runs_stage3/night.log 2>&1 &

set -eu
cd "$(dirname "$0")"
PY=python
[ -x .venv/bin/python ] && PY=.venv/bin/python

systemd-inhibit --what=sleep:idle "$PY" run_stage3.py
"$PY" plot_stage3.py
