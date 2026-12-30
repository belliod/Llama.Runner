#!/usr/bin/env bash
# ---------------------------------------------------------------------------
# Llama.Runner 打包脚本（生成 Linux 单文件可执行程序）
#   ./build-linux.sh
# 产物：dist/Llama.Runner
# ---------------------------------------------------------------------------
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

PYTHON_BIN="${PYTHON_BIN:-python3}"
info() { printf '\033[1;34m[Llama.Runner]\033[0m %s\n' "$*"; }
fail() { printf '\033[1;31m[Llama.Runner]\033[0m %s\n' "$*" >&2; exit 1; }

command -v "$PYTHON_BIN" >/dev/null 2>&1 || fail "未找到 $PYTHON_BIN"

if ! "$PYTHON_BIN" -c "import PySide6" >/dev/null 2>&1; then
  fail "缺少 PySide6，请先执行：$PYTHON_BIN -m pip install PySide6"
fi

if ! "$PYTHON_BIN" -c "import PyInstaller" >/dev/null 2>&1; then
  info "安装 PyInstaller ..."
  "$PYTHON_BIN" -m pip install --user pyinstaller
fi

info "开始打包 ..."
"$PYTHON_BIN" -m PyInstaller \
  --noconfirm --clean --onefile --windowed \
  --name "Llama.Runner" \
  --add-data "icons:icons" \
  --distpath "dist" \
  --workpath "build" \
  --specpath "build" \
  llama-runner.py

chmod +x "dist/Llama.Runner" 2>/dev/null || true
info "打包完成 ✅  可执行文件：$SCRIPT_DIR/dist/Llama.Runner"
