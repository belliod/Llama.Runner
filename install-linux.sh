#!/usr/bin/env bash
# ---------------------------------------------------------------------------
# Llama.Runner 一键安装脚本（Linux Mint / Ubuntu / Debian）
#
#   ./install-linux.sh              仅安装程序与桌面快捷方式
#   ./install-linux.sh --with-deps  同时安装系统依赖（需要 sudo）
#   ./install-linux.sh --uninstall  卸载
# ---------------------------------------------------------------------------
set -euo pipefail

APP_NAME="llama-runner"
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
INSTALL_DIR="${INSTALL_DIR:-$HOME/.local/share/$APP_NAME}"
DATA_HOME="${XDG_DATA_HOME:-$HOME/.local/share}"
DESKTOP_DIR="$DATA_HOME/applications"
ICON_SVG_DIR="$DATA_HOME/icons/hicolor/scalable/apps"
ICON_PNG_DIR="$DATA_HOME/icons/hicolor/256x256/apps"
# 备用配置位置（程序目录不可写时使用）
FALLBACK_CONFIG_FILE="$HOME/.config/llama-runner/config.json"

info() { printf '\033[1;34m[Llama.Runner]\033[0m %s\n' "$*"; }
warn() { printf '\033[1;33m[Llama.Runner]\033[0m %s\n' "$*"; }
fail() { printf '\033[1;31m[Llama.Runner]\033[0m %s\n' "$*" >&2; exit 1; }

WITH_DEPS=0
UNINSTALL=0
for arg in "$@"; do
  case "$arg" in
    --with-deps) WITH_DEPS=1 ;;
    --uninstall) UNINSTALL=1 ;;
    -h|--help)
      sed -n '2,10p' "$0"
      exit 0
      ;;
    *) fail "未知参数：$arg" ;;
  esac
done

# ── 卸载 ────────────────────────────────────────────────────────────────
if [ "$UNINSTALL" -eq 1 ]; then
  info "正在卸载 $APP_NAME ..."
  rm -f "$DESKTOP_DIR/$APP_NAME.desktop"
  rm -f "$ICON_SVG_DIR/$APP_NAME.svg"
  rm -f "$ICON_PNG_DIR/$APP_NAME.png"
  rm -rf "$INSTALL_DIR"
  command -v update-desktop-database >/dev/null 2>&1 && \
    update-desktop-database "$DESKTOP_DIR" >/dev/null 2>&1 || true
  info "已卸载完成"
  echo "  如需同时删除用户配置：rm -f $FALLBACK_CONFIG_FILE"
  exit 0
fi

# ── 依赖检查 ────────────────────────────────────────────────────────────
command -v python3 >/dev/null 2>&1 || fail "未找到 python3，请先执行：sudo apt install python3 python3-venv"

if ! python3 -c "import PySide6" >/dev/null 2>&1; then
  if [ "$WITH_DEPS" -eq 1 ]; then
    info "安装系统依赖（python3-pyside6 / libxcb-cursor0）..."
    sudo apt-get update
    sudo apt-get install -y python3-pyside6 libxcb-cursor0
  else
    fail "缺少 PySide6 依赖。执行 ./install-linux.sh --with-deps 自动安装，或手动执行：
     sudo apt install python3-pyside6 libxcb-cursor0"
  fi
fi

# ── 安装程序文件 ────────────────────────────────────────────────────────
info "安装到 $INSTALL_DIR ..."
mkdir -p "$INSTALL_DIR" "$INSTALL_DIR/icons" "$INSTALL_DIR/config"
cp -f "$SCRIPT_DIR/llama-runner.py" "$INSTALL_DIR/llama-runner.py"
cp -f "$SCRIPT_DIR/run.sh" "$INSTALL_DIR/run.sh"
chmod +x "$INSTALL_DIR/run.sh"
[ -f "$SCRIPT_DIR/icons/logo.svg" ] && cp -f "$SCRIPT_DIR/icons/logo.svg" "$INSTALL_DIR/icons/logo.svg"
[ -f "$SCRIPT_DIR/config/config.json" ] && cp -f "$SCRIPT_DIR/config/config.json" "$INSTALL_DIR/config/config.json" || true

# ── 桌面快捷方式 ────────────────────────────────────────────────────────
info "创建桌面快捷方式 ..."
mkdir -p "$DESKTOP_DIR" "$ICON_SVG_DIR" "$ICON_PNG_DIR"
cat > "$DESKTOP_DIR/$APP_NAME.desktop" <<EOF
[Desktop Entry]
Type=Application
Version=1.0
Name=Llama.Runner
Name[zh_CN]=Llama.Runner 推理服务管理器
Comment=llama.cpp llama-server graphical manager
Comment[zh_CN]=llama.cpp llama-server 图形化管理工具
Exec="$INSTALL_DIR/run.sh"
Icon=$APP_NAME
Terminal=false
Categories=Development;Utility;
Keywords=llama;llama.cpp;gguf;ai;llm;server;
StartupNotify=true
StartupWMClass=Llama.Runner
EOF
chmod +x "$DESKTOP_DIR/$APP_NAME.desktop"

# ── 图标 ────────────────────────────────────────────────────────────────
if [ -f "$SCRIPT_DIR/icons/logo.svg" ]; then
  cp -f "$SCRIPT_DIR/icons/logo.svg" "$ICON_SVG_DIR/$APP_NAME.svg"
  if command -v rsvg-convert >/dev/null 2>&1; then
    rsvg-convert -w 256 -h 256 "$SCRIPT_DIR/icons/logo.svg" -o "$ICON_PNG_DIR/$APP_NAME.png" && \
      info "已生成 PNG 图标"
  elif command -v convert >/dev/null 2>&1; then
    convert -background none -resize 256x256 "$SCRIPT_DIR/icons/logo.svg" "$ICON_PNG_DIR/$APP_NAME.png" && \
      info "已生成 PNG 图标"
  else
    warn "未找到 rsvg-convert / ImageMagick，仅安装 SVG 图标（不影响使用）"
  fi
else
  warn "未找到 icons/logo.svg，跳过图标安装（不影响使用）"
fi

command -v update-desktop-database >/dev/null 2>&1 && \
  update-desktop-database "$DESKTOP_DIR" >/dev/null 2>&1 || true
command -v gtk-update-icon-cache >/dev/null 2>&1 && \
  gtk-update-icon-cache -f -t "$DATA_HOME/icons/hicolor" >/dev/null 2>&1 || true

info "安装完成 ✅"
cat <<EOF

启动方式：
  1) 应用程序菜单中搜索 "Llama.Runner"
  2) 或在终端执行：$INSTALL_DIR/run.sh
  3) 或在项目目录执行：./run.sh

下一步：
  - 准备 llama-server 可执行文件（Linux 版通常名为 llama-server，无 .exe 后缀）
  - 准备 .gguf 模型文件
  - 在界面中点击"浏览..."选择上述文件路径
EOF
