#!/bin/zsh
cd "$(dirname "$0")" || exit 1
if ! command -v python3 >/dev/null; then echo "需要 Python 3.9 或以上版本"; read; exit 1; fi
if curl -fsS --max-time 2 http://127.0.0.1:18317/owner | grep -q '陶仙居'; then
  open http://127.0.0.1:18317/owner
  echo "已打开正在运行的陶仙居，请保留原服务窗口。"
else
  (sleep 2; open http://127.0.0.1:18317/owner) &
  python3 server.py
fi
