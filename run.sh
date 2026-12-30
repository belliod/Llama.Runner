#!/usr/bin/env bash
# Llama.Runner 启动脚本（Linux）
# 用法：./run.sh
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PYTHON_BIN="${PYTHON_BIN:-python3}"

if ! command -v "$PYTHON_BIN" >/dev/null 2>&1; then
  echo "错误：未找到 $PYTHON_BIN，请先安装 Python 3.8+" >&2
  echo "     sudo apt install python3 python3-venv" >&2
  exit 1
fi

if ! "$PYTHON_BIN" -c "import PySide6" >/dev/null 2>&1; then
  echo "错误：缺少 PySide6 依赖" >&2
  echo "     系统包方式：sudo apt install python3-pyside6" >&2
  echo "     虚拟环境方式：python3 -m venv .venv && .venv/bin/pip install -r requirements.txt" >&2
  echo "     然后执行：PYTHON_BIN=$SCRIPT_DIR/.venv/bin/python ./run.sh" >&2
  exit 1
fi

exec "$PYTHON_BIN" "$SCRIPT_DIR/llama-runner.py" "$@"
