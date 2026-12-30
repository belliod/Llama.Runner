# -*- coding: utf-8 -*-
"""
Llama.Runner
一个基于 PySide6 的 llama.cpp llama-server 图形化管理工具
支持 Windows / Linux Mint (X11 & Wayland) / macOS

Author: 田俊伟
Date: 2026-08-01
Version: 2.0 (跨平台版)
"""
import os
import sys
import json
import signal
import subprocess
from datetime import datetime
from pathlib import Path

from PySide6.QtGui import QFont, QIcon, QAction, QFontDatabase
from PySide6.QtCore import Qt, Signal, QTimer, QThread
from PySide6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QLabel, QLineEdit, QPushButton, QTextEdit, QGroupBox,
    QFileDialog, QMessageBox, QCheckBox, QSpinBox, QSplitter,
    QGridLayout, QFormLayout, QSystemTrayIcon, QMenu
)

# ── 平台判定 ────────────────────────────────────────────────
IS_WINDOWS = sys.platform.startswith("win")
IS_MAC = sys.platform == "darwin"
IS_LINUX = sys.platform.startswith("linux")


# ── 路径解析（兼容源码运行 / PyInstaller 打包） ────────────────
def _app_dir() -> Path:
    """程序所在目录：打包后为可执行文件目录，源码运行为脚本目录"""
    if getattr(sys, "frozen", False):
        return Path(sys.executable).resolve().parent
    return Path(__file__).resolve().parent


def _resource_dir() -> Path:
    """只读资源目录（icons 等）：打包后位于 _MEIPASS 解包目录"""
    meipass = getattr(sys, "_MEIPASS", None)
    if meipass:
        return Path(meipass)
    return _app_dir()


APP_DIR = _app_dir()
RESOURCE_DIR = _resource_dir()
ICON_PATH = RESOURCE_DIR / "icons" / "logo.svg"
CONFIG_DIR = APP_DIR / "config"
CONFIG_FILE = CONFIG_DIR / "config.json"
# 安装到系统目录（无写权限）时的备用配置位置
FALLBACK_CONFIG_FILE = Path.home() / ".config" / "llama-runner" / "config.json"


def resolve_config_file() -> Path:
    """优先使用程序目录下的 config/config.json；不可写时回退到 ~/.config"""
    try:
        if os.access(str(APP_DIR), os.W_OK):
            return CONFIG_FILE
    except OSError:
        pass
    return FALLBACK_CONFIG_FILE


# ── 字体（Linux Mint 通常没有微软雅黑） ──────────────────────
_FONT_FAMILY_CACHE = None


def ui_font_family() -> str:
    """按平台挑选一个可用的中文界面字体，找不到时回退到通用无衬线字体"""
    global _FONT_FAMILY_CACHE
    if _FONT_FAMILY_CACHE:
        return _FONT_FAMILY_CACHE

    if IS_WINDOWS:
        preferred = ["Microsoft YaHei UI", "Microsoft YaHei", "微软雅黑", "Segoe UI"]
    elif IS_MAC:
        preferred = ["PingFang SC", "Heiti SC", "Hiragino Sans GB", "Helvetica Neue"]
    else:
        preferred = [
            "Noto Sans CJK SC", "Noto Sans CJK JP", "Noto Sans CJK TC",
            "Source Han Sans SC", "WenQuanYi Micro Hei", "WenQuanYi Zen Hei",
            "Noto Sans", "DejaVu Sans",
        ]

    try:
        families = set(QFontDatabase.families())
    except Exception:
        families = set()

    family = "Sans Serif"
    for name in preferred:
        if name in families:
            family = name
            break
    _FONT_FAMILY_CACHE = family
    return family


# ── 命令行解析（Windows / POSIX 通用） ────────────────────────
def split_command(command: str) -> list:
    """把命令行字符串拆成 argv 列表，支持带空格的引号路径。

    Windows 下保留反斜杠、单引号视为普通字符；
    POSIX 下同时支持单引号与双引号。
    """
    args = []
    current = ""
    quote = None
    started = False

    for ch in command:
        if quote is not None:
            if ch == quote:
                quote = None
            else:
                current += ch
        elif ch == '"':
            quote = ch
            started = True
        elif ch == "'" and not IS_WINDOWS:
            quote = ch
            started = True
        elif ch.isspace():
            if started:
                args.append(current)
                current = ""
                started = False
        else:
            current += ch
            started = True

    if started:
        args.append(current)
    return args


def quote_path(path: str) -> str:
    """路径含空格时加引号，保证生成的命令可直接执行"""
    if path and (" " in path or "\t" in path):
        return '"' + path + '"'
    return path


def executable_filter() -> str:
    """按平台给出可执行文件的文件过滤规则"""
    if IS_WINDOWS:
        return "可执行文件 (*.exe);;所有文件 (*)"
    return "所有文件 (*);;llama-server (llama-server)"


class LlamaRunnerWindow(QMainWindow):
    ACCENT_COLOR = "#2D5F8A"
    BG_COLOR = "#F5F7FA"
    CARD_BG = "#FFFFFF"
    BORDER_COLOR = "#D0D7DE"
    TEXT_PRIMARY = "#1F2937"
    TEXT_SECONDARY = "#6B7280"
    BTN_START = "#10B981"
    BTN_STOP = "#EF4444"
    BTN_SCHEDULE = "#3B82F6"

    def __init__(self):
        super().__init__()
        self.setWindowTitle("Llama.Runner")
        self.setWindowIcon(QIcon(str(ICON_PATH)))
        self.setMinimumSize(1100, 640)
        self.resize(1100, 640)

        self.worker = None
        self.tray_icon = None
        self.tray_available = False
        self._apply_global_style()
        self._build_ui()
        self._setup_tray()
        self._load_config()
        self._setup_schedule_timer()

    def _build_ui(self):
        central = QWidget()
        self.setCentralWidget(central)
        main_layout = QVBoxLayout(central)
        main_layout.setContentsMargins(6, 0, 6, 8)
        main_layout.setSpacing(8)

        # ── 标题居中 + 字体放大 ───────────────────────────────
        title_label = QLabel("Llama.Runner")
        title_label.setFont(QFont(ui_font_family(), 18, QFont.Bold))
        title_label.setAlignment(Qt.AlignCenter)
        title_label.setStyleSheet(f"color: {self.ACCENT_COLOR}; padding: 6px 0 10px 0;")
        main_layout.addWidget(title_label)

        splitter = QSplitter(Qt.Horizontal)
        splitter.setHandleWidth(4)
        # 注意：QSS 不支持 "#" 行内注释，写了会导致整段样式表解析失败
        splitter.setStyleSheet(f"""
            QSplitter::handle {{
                background-color: {self.BORDER_COLOR};
                border-radius: 2px;
            }}
            QSplitter::handle:hover {{
                background-color: {self.ACCENT_COLOR};
            }}
        """)

        left_widget = self._build_left_panel()
        right_widget = self._build_right_panel()
        splitter.addWidget(left_widget)
        splitter.addWidget(right_widget)
        splitter.setSizes([580, 480])
        left_widget.setMinimumWidth(460)
        right_widget.setMinimumWidth(400)

        main_layout.addWidget(splitter, stretch=1)

        self.statusBar().showMessage("就绪")
        right_label = QLabel("auth: Javen")
        right_label.setStyleSheet("color: #ffffff; font-size: 12px;")
        self.statusBar().addPermanentWidget(right_label)
        self.statusBar().setStyleSheet("QStatusBar{background-color: #2D5F8A; color: #FFFFFF; font-size: 12px;}")

    # ── 左侧面板 ─────────────────────────────────────────────
    def _build_left_panel(self):
        widget = QWidget()
        layout = QVBoxLayout(widget)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(10)

        label_style = f"font-size:10pt; color:{self.TEXT_PRIMARY}; font-weight:500;"

        # llama-server 路径
        path_group = QGroupBox("llama-server 路径")
        path_layout = QHBoxLayout(path_group)
        path_layout.setSpacing(8)
        self.server_path_input = QLineEdit()
        self.server_path_input.setPlaceholderText("选择 llama-server 可执行文件的路径...")
        browse_btn = QPushButton("浏览...")
        browse_btn.setFixedWidth(72)
        browse_btn.setCursor(Qt.PointingHandCursor)
        browse_btn.setStyleSheet(self._btn_style(self.ACCENT_COLOR))
        browse_btn.clicked.connect(lambda: self._browse_server())
        path_layout.addWidget(self.server_path_input)
        path_layout.addWidget(browse_btn)
        layout.addWidget(path_group)

        # 模型与运行参数
        param_group = QGroupBox("模型与运行参数")
        param_layout = QVBoxLayout(param_group)
        param_layout.setContentsMargins(5, 5, 5, 5)
        param_layout.setSpacing(6)

        # 模型文件路径
        model_row = QHBoxLayout()
        model_row.setSpacing(8)
        lbl_model = QLabel("模型路径")
        lbl_model.setStyleSheet(label_style)
        lbl_model.setFixedWidth(80)
        self.model_input = QLineEdit()
        self.model_input.setPlaceholderText("选择 .gguf 模型文件...")
        model_browse = QPushButton("浏览...")
        model_browse.setFixedWidth(72)
        model_browse.setCursor(Qt.PointingHandCursor)
        model_browse.setStyleSheet(self._btn_style(self.ACCENT_COLOR))
        model_browse.clicked.connect(lambda: self._browse_model())
        model_row.addWidget(lbl_model)
        model_row.addWidget(self.model_input)
        model_row.addWidget(model_browse)
        param_layout.addLayout(model_row)

        # mmproj模型文件路径
        mmproj_row = QHBoxLayout()
        mmproj_row.setSpacing(8)
        lbl_mmproj_model = QLabel("mmproj模型")
        lbl_mmproj_model.setStyleSheet(label_style)
        lbl_mmproj_model.setFixedWidth(80)
        self.mmproj_input = QLineEdit()
        self.mmproj_input.setPlaceholderText("选择 .gguf 模型文件...")
        model_mmproj_browse = QPushButton("浏览...")
        model_mmproj_browse.setFixedWidth(72)
        model_mmproj_browse.setCursor(Qt.PointingHandCursor)
        model_mmproj_browse.setStyleSheet(self._btn_style(self.ACCENT_COLOR))
        model_mmproj_browse.clicked.connect(lambda: self._browse_mmproj_model())
        mmproj_row.addWidget(lbl_mmproj_model)
        mmproj_row.addWidget(self.mmproj_input)
        mmproj_row.addWidget(model_mmproj_browse)
        param_layout.addLayout(mmproj_row)

        # 两列网格：IP、端口号、上下文大小、GPU层数、并发数、flash-attn
        grid = QGridLayout()
        grid.setHorizontalSpacing(23)
        grid.setVerticalSpacing(8)

        lbl_ip = QLabel("IP 地址")
        lbl_ip.setStyleSheet(label_style)
        self.ip_edit = QLineEdit("0.0.0.0")
        self.ip_edit.setPlaceholderText("例如 0.0.0.0")
        self.ip_edit.textChanged.connect(self._update_command_display)
        grid.addWidget(lbl_ip, 0, 0)
        grid.addWidget(self.ip_edit, 0, 1)

        lbl_port = QLabel("端口号")
        lbl_port.setStyleSheet(label_style)
        self.port_spin = QLineEdit()
        self.port_spin.setText("8080")
        self.port_spin.textChanged.connect(self._update_command_display)
        grid.addWidget(lbl_port, 0, 2)
        grid.addWidget(self.port_spin, 0, 3)

        lbl_ctx = QLabel("上下文大小")
        lbl_ctx.setStyleSheet(label_style)
        self.ctx_spin = QLineEdit()
        self.ctx_spin.setText("32768")
        self.ctx_spin.textChanged.connect(self._update_command_display)
        grid.addWidget(lbl_ctx, 1, 0)
        grid.addWidget(self.ctx_spin, 1, 1)

        lbl_gpu = QLabel("GPU 层数")
        lbl_gpu.setStyleSheet(label_style)
        self.gpu_spin = QLineEdit()
        self.gpu_spin.textChanged.connect(self._update_command_display)
        grid.addWidget(lbl_gpu, 1, 2)
        grid.addWidget(self.gpu_spin, 1, 3)

        lbl_threads = QLabel("并发数")
        lbl_threads.setStyleSheet(label_style)
        self.threads_spin = QLineEdit()
        self.threads_spin.textChanged.connect(self._update_command_display)
        grid.addWidget(lbl_threads, 2, 0)
        grid.addWidget(self.threads_spin, 2, 1)

        lbl_flash = QLabel("Flash Attn")
        lbl_flash.setStyleSheet(label_style)
        self.flash_attn_check = QCheckBox("启用 flash-attn 加速")
        self.flash_attn_check.setChecked(False)
        self.flash_attn_check.stateChanged.connect(self._update_command_display)
        grid.addWidget(lbl_flash, 2, 2)
        grid.addWidget(self.flash_attn_check, 2, 3)

        grid.setColumnStretch(1, 1)
        grid.setColumnStretch(3, 1)
        param_layout.addLayout(grid)

        # 额外参数
        extra_row = QHBoxLayout()
        extra_row.setSpacing(8)
        lbl_extra = QLabel("额外参数")
        lbl_extra.setStyleSheet(label_style)
        lbl_extra.setFixedWidth(80)
        self.extra_args_edit = QTextEdit()
        self.extra_args_edit.setFixedHeight(35)
        self.extra_args_edit.setVerticalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.extra_args_edit.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.extra_args_edit.setTabChangesFocus(True)
        self.extra_args_edit.document().setDocumentMargin(2)
        self.extra_args_edit.setPlaceholderText('可选，如 --alias "my-model-name" --mlock')
        self.extra_args_edit.textChanged.connect(self._update_command_display)
        extra_row.addWidget(lbl_extra)
        extra_row.addWidget(self.extra_args_edit)
        param_layout.addLayout(extra_row)

        layout.addWidget(param_group)

        # ── 定时启/停设置 ─────────────────────────────────────
        schedule_group = QGroupBox("定时启/停设置")
        schedule_layout = QFormLayout()
        schedule_layout.setContentsMargins(6, 6, 6, 6)
        schedule_layout.setHorizontalSpacing(12)
        schedule_layout.setVerticalSpacing(8)

        # 启用定时任务
        schedule_enable_label = QLabel("启用定时任务:")
        schedule_enable_label.setStyleSheet(label_style)
        self.schedule_enable = QCheckBox()
        self.schedule_enable.setChecked(False)
        self.schedule_enable.setEnabled(False)
        self.schedule_enable.stateChanged.connect(lambda state: self.update_schedule_ui(state))
        schedule_layout.addRow(schedule_enable_label, self.schedule_enable)

        k2 = QLabel()
        k2.setMinimumWidth(140)

        # 启动时间
        start_hour_label = QLabel("启动时间:")
        start_hour_label.setStyleSheet(label_style)
        start_time_layout = QHBoxLayout()
        self.start_hour_spin = QSpinBox()
        self.start_hour_spin.setRange(0, 23)
        self.start_hour_spin.setValue(8)
        self.start_hour_spin.setAlignment(Qt.AlignRight)
        self.start_hour_spin.setMinimumWidth(100)
        start_time_layout.addWidget(self.start_hour_spin)
        start_time_layout.addWidget(QLabel(" 时"))
        self.start_minute_spin = QSpinBox()
        self.start_minute_spin.setRange(0, 59)
        self.start_minute_spin.setValue(0)
        self.start_minute_spin.setAlignment(Qt.AlignRight)
        self.start_minute_spin.setMinimumWidth(100)
        start_time_layout.addWidget(self.start_minute_spin)
        start_time_layout.addWidget(QLabel(" 分"))
        start_time_layout.addWidget(k2)
        schedule_layout.addRow(start_hour_label, start_time_layout)

        # 停止时间
        stop_hour_label = QLabel("停止时间:")
        stop_hour_label.setStyleSheet(label_style)
        stop_time_layout = QHBoxLayout()
        self.stop_hour_spin = QSpinBox()
        self.stop_hour_spin.setRange(0, 23)
        self.stop_hour_spin.setValue(20)
        self.stop_hour_spin.setAlignment(Qt.AlignRight)
        self.stop_hour_spin.setMinimumWidth(100)
        stop_time_layout.addWidget(self.stop_hour_spin)
        stop_time_layout.addWidget(QLabel(" 时"))
        self.stop_minute_spin = QSpinBox()
        self.stop_minute_spin.setRange(0, 59)
        self.stop_minute_spin.setValue(0)
        self.stop_minute_spin.setAlignment(Qt.AlignRight)
        self.stop_minute_spin.setMinimumWidth(100)
        stop_time_layout.addWidget(self.stop_minute_spin)
        stop_time_layout.addWidget(QLabel(" 分"))
        stop_time_layout.addWidget(k2)
        schedule_layout.addRow(stop_hour_label, stop_time_layout)

        schedule_group.setLayout(schedule_layout)
        layout.addWidget(schedule_group)

        # 控制按钮
        btn_layout = QHBoxLayout()
        btn_layout.setSpacing(10)
        btn_layout.setContentsMargins(0, 4, 0, 0)

        self.start_btn = QPushButton("▶  启动服务")
        self.start_btn.setCursor(Qt.PointingHandCursor)
        self.start_btn.setStyleSheet(self._btn_style(self.BTN_START, large=True))
        self.start_btn.setMaximumWidth(160)
        self.start_btn.clicked.connect(self._start_server)

        self.stop_btn = QPushButton("■  停止服务")
        self.stop_btn.setCursor(Qt.PointingHandCursor)
        self.stop_btn.setStyleSheet(self._btn_style(self.BTN_STOP, large=True))
        self.stop_btn.setMaximumWidth(160)
        self.stop_btn.clicked.connect(self._stop_server)

        self.schedule_btn = QPushButton("⌚️  定时启停")
        self.schedule_btn.setCursor(Qt.PointingHandCursor)
        self.schedule_btn.setStyleSheet(self._btn_style(self.BTN_SCHEDULE, large=True))
        self.schedule_btn.setMaximumWidth(160)
        self.schedule_btn.clicked.connect(self._schedule_service)

        btn_layout.addWidget(self.start_btn)
        btn_layout.addWidget(self.stop_btn)
        btn_layout.addWidget(self.schedule_btn)
        layout.addLayout(btn_layout)

        layout.addStretch()
        return widget

    # ── 右侧面板：命令 + 日志 ─────────────────────────────────
    def _build_right_panel(self):
        widget = QWidget()
        layout = QVBoxLayout(widget)
        layout.setContentsMargins(0, 0, 0, 10)
        layout.setSpacing(10)

        cmd_group = QGroupBox("完整的启动命令")
        cmd_layout = QVBoxLayout(cmd_group)
        cmd_layout.setContentsMargins(0, 0, 0, 0)
        self.command_display = QTextEdit()
        self.command_display.setReadOnly(False)
        self.command_display.setMaximumHeight(120)
        self.command_display.setPlaceholderText("启动命令将根据左侧参数自动生成，也可手动编辑...")
        cmd_layout.addWidget(self.command_display)
        layout.addWidget(cmd_group)

        log_group = QGroupBox("实时日志输出")
        log_layout = QVBoxLayout(log_group)
        log_layout.setContentsMargins(0, 0, 0, 0)
        self.log_output = QTextEdit()
        self.log_output.setReadOnly(True)
        self.log_output.setPlaceholderText("服务启动后，日志将在此处实时显示...")
        log_layout.addWidget(self.log_output)
        layout.addWidget(log_group, stretch=1)

        return widget

    # ── 定时任务 UI 联动 ──────────────────────────────────────
    def update_schedule_ui(self, state):
        """启用/禁用定时任务时的 UI 更新"""
        if state == 0:
            self.start_hour_spin.setEnabled(True)
            self.start_minute_spin.setEnabled(True)
            self.stop_hour_spin.setEnabled(True)
            self.stop_minute_spin.setEnabled(True)
        else:
            self.start_hour_spin.setEnabled(False)
            self.start_minute_spin.setEnabled(False)
            self.stop_hour_spin.setEnabled(False)
            self.stop_minute_spin.setEnabled(False)

    # 组件 样式
    def _apply_global_style(self):
        self.setStyleSheet(f"""
            QMainWindow {{
                background-color: {self.BG_COLOR};
            }}
            QGroupBox {{
                font-size: 12pt;
                font-weight: bold;
                color: {self.ACCENT_COLOR};
                border: 1px solid {self.BORDER_COLOR};
                border-radius: 8px;
                margin-top: 14px;
                padding: 18px 12px 12px 12px;
                background-color: {self.CARD_BG};
            }}
            QGroupBox::title {{
                subcontrol-origin: margin;
                subcontrol-position: top left;
                left: 14px;
                padding: 0 8px;
                background-color: {self.CARD_BG};
            }}
            QLabel {{
                color: {self.TEXT_PRIMARY};
                /* font-size: 10pt; */
            }}
            QLineEdit, QSpinBox {{
                padding: 6px 10px;
                border: 1px solid {self.BORDER_COLOR};
                font-size: 10pt;
                background-color: #FAFBFC;
                color: {self.TEXT_PRIMARY};
            }}
            QLineEdit:focus, QSpinBox:focus {{
                border: 1px solid {self.ACCENT_COLOR};
                background-color: #FFFFFF;
            }}

            QTextEdit {{
                padding: 6px 10px;
                border: 1px solid {self.BORDER_COLOR};
                border-radius: 6px;
                font-size: 10pt;
                background-color: #FAFBFC;
                color: {self.TEXT_PRIMARY};
            }}
            QTextEdit:focus {{
                border: 1px solid {self.ACCENT_COLOR};
                background-color: #FFFFFF;
            }}

            QCheckBox {{
                font-size: 10pt;
                color: {self.TEXT_PRIMARY};
                spacing: 6px;
            }}
            QCheckBox::indicator {{
                width: 16px;
                height: 16px;
                border-radius: 3px;
                border: 1px solid {self.BORDER_COLOR};
            }}
            QCheckBox::indicator:checked {{
                background-color: {self.ACCENT_COLOR};
                border: 1px solid {self.ACCENT_COLOR};
            }}
        """)

    def _btn_style(self, color, large=False, disabled=False):
        h = "36px" if large else "26px"
        fs = "11pt" if large else "10pt"
        fw = "bold" if large else "normal"
        if disabled:
            return f"""
                QPushButton {{
                    background-color: #D1D5DB; color: #9CA3AF;
                    border: none; border-radius: 6px;
                    padding: 0 18px; min-height: {h}; font-size: {fs}; font-weight: {fw};
                }}
            """
        dark = self._darken(color, 0.15)
        return f"""
            QPushButton {{
                background-color: {color}; color: #FFFFFF;
                border: none; border-radius: 6px;
                padding: 0 18px; min-height: {h}; font-size: {fs}; font-weight: {fw};
            }}
            QPushButton:hover {{ background-color: {dark}; }}
            QPushButton:pressed {{ background-color: {self._darken(color, 0.25)}; }}
            QPushButton:disabled {{
                background-color: #D1D5DB; color: #9CA3AF;
            }}
        """

    @staticmethod
    def _darken(hex_color, factor):
        hex_color = hex_color.lstrip('#')
        r = int(hex_color[0:2], 16)
        g = int(hex_color[2:4], 16)
        b = int(hex_color[4:6], 16)
        r = max(0, int(r * (1 - factor)))
        g = max(0, int(g * (1 - factor)))
        b = max(0, int(b * (1 - factor)))
        return f"#{r:02x}{g:02x}{b:02x}"

    # ================================================================
    #  功能方法
    # ================================================================
    def _browse_server(self):
        path, _ = QFileDialog.getOpenFileName(self, "选择 llama-server", "", executable_filter())
        if path:
            self.server_path_input.setText(path)
            self._update_command_display()

    def _browse_model(self):
        path, _ = QFileDialog.getOpenFileName(self, "选择模型文件", "", "GGUF 模型 (*.gguf);;所有文件 (*)")
        if path:
            self.model_input.setText(path)
            self._update_command_display()

    def _browse_mmproj_model(self):
        path, _ = QFileDialog.getOpenFileName(self, "选择模型文件", "", "GGUF 模型 (*.gguf);;所有文件 (*)")
        if path:
            self.mmproj_input.setText(path)
            self._update_command_display()

    def _update_command_display(self):
        server_path = self.server_path_input.text().strip()
        model_path = self.model_input.text().strip()
        mmproj_path = self.mmproj_input.text().strip()
        ip = self.ip_edit.text().strip()
        port = self.port_spin.text().strip()
        ctx = self.ctx_spin.text().strip()
        ngl = self.gpu_spin.text().strip()
        threads = self.threads_spin.text().strip()
        extra = self.extra_args_edit.toPlainText().strip()

        parts = []
        if server_path:
            parts.append(quote_path(server_path))
        if model_path:
            parts.append("-m {0}".format(quote_path(model_path)))
        if mmproj_path:
            parts.append("--mmproj {0}".format(quote_path(mmproj_path)))
        if ip:
            parts.extend(["--host", ip])
        if port:
            parts.extend(["--port", port])
        if ctx:
            parts.extend(["-c", ctx])
        if ngl:
            parts.extend(["-ngl", ngl])
        if threads:
            parts.extend(["--parallel", threads])
        if self.flash_attn_check.isChecked():
            parts.extend(["--flash-attn on"])
        if extra:
            parts.extend([extra])

        command_cmd = " ".join(parts)
        if self.command_display:
            self.command_display.setText(command_cmd)

    # ── 定时任务定时器 ──────────────────────────────────────────────
    def _setup_schedule_timer(self):
        self.schedule_timer = QTimer()
        self.schedule_timer.setInterval(5000)  # 每5秒检查一次
        self.schedule_timer.timeout.connect(self._check_schedule)
        self.schedule_timer.start()

    ## 开启 定时启/停任务
    def _schedule_service(self):
        self.schedule_enable.setChecked(True)
        self._save_config()

    ## 启动服务
    def _start_server(self):
        self.schedule_enable.setChecked(False)
        self.run_server()

    ## 运行服务
    def run_server(self):
        cmd = self.command_display.toPlainText().strip()
        if not cmd:
            QMessageBox.warning(self, "提示", "请先生成或填写完整的启动命令！")
            return

        # 若已有实例在运行，先停掉再启动
        if self.worker and self.worker.isRunning():
            self._stop_server()

        self.worker = ServerWorker(cmd=cmd)
        self.worker.status_signal.connect(self.append_log)
        self.worker.output_signal.connect(self.append_log)
        self.worker.run_finished_signal.connect(self._on_server_finished)
        self.worker.start()

        self.statusBar().showMessage("状态: 正在启动 llama-server...")
        self.start_btn.setEnabled(False)
        self.schedule_btn.setEnabled(False)

        self._save_config()

    ## 服务退出回调
    def _on_server_finished(self, ok):
        self.start_btn.setEnabled(True)
        self.schedule_btn.setEnabled(True)
        if not self.schedule_enable.isChecked():
            self.statusBar().showMessage("状态: 服务未运行")

    ## 停止服务
    def _stop_server(self):
        self.start_btn.setEnabled(True)
        self.schedule_btn.setEnabled(True)
        self.schedule_enable.setChecked(False)
        if self.worker and self.worker.isRunning():
            self.worker.stop()
            self.worker.wait(6000)
            self.append_log("服务已停止")

    ## 定时启/停任务
    def _check_schedule(self):
        if self.schedule_enable.isChecked():
            start_hour = self.start_hour_spin.value()
            start_minute = self.start_minute_spin.value()
            stop_hour = self.stop_hour_spin.value()
            stop_minute = self.stop_minute_spin.value()

            current_time = datetime.now()
            current_hour = current_time.hour
            current_minute = current_time.minute

            # 将小时和分钟转换为分钟数
            start_time_minutes = start_hour * 60 + start_minute
            stop_time_minutes = stop_hour * 60 + stop_minute
            current_minutes = current_hour * 60 + current_minute

            # 支持跨天时间段（例如 23:30 启动、01:30 停止）
            if start_time_minutes <= stop_time_minutes:
                in_window = start_time_minutes <= current_minutes <= stop_time_minutes
            else:
                in_window = current_minutes >= start_time_minutes or current_minutes <= stop_time_minutes

            if in_window:
                self.statusBar().showMessage(
                    f"状态: 定时任务 - 服务运行中 (启动: {start_time_minutes // 60}:{start_time_minutes % 60:02d}, 停止: {stop_time_minutes // 60}:{stop_time_minutes % 60:02d})")
                if not self.worker or not self.worker.isRunning():
                    self.run_server()
            else:
                self.statusBar().showMessage(
                    f"状态: 定时任务 - 服务未运行 (当前: {current_hour}:{current_minute:02d})")
                if self.worker and self.worker.isRunning():
                    self._stop_server()
                    self.schedule_enable.setChecked(True)
        else:
            if not self.worker or not self.worker.isRunning():
                self.statusBar().showMessage("状态: 服务未运行")
            else:
                self.statusBar().showMessage("状态: 服务运行中")

    # ── 配置持久化 ────────────────────────────────────────────
    def _config_paths(self):
        """返回读取时的候选路径（程序目录优先，其次用户配置目录）"""
        candidates = [CONFIG_FILE]
        fallback = FALLBACK_CONFIG_FILE
        if fallback != CONFIG_FILE:
            candidates.append(fallback)
        return candidates

    def _save_config(self):
        config_file = resolve_config_file()
        config = {
            "server_path": self.server_path_input.text(),
            "model_path": self.model_input.text(),
            "mmproj_path": self.mmproj_input.text(),
            "ip": self.ip_edit.text(),
            "port": self.port_spin.text(),
            "ctx_size": self.ctx_spin.text(),
            "gpu_layers": self.gpu_spin.text(),
            "threads": self.threads_spin.text(),
            "flash_attn": self.flash_attn_check.isChecked(),
            "extra_args": self.extra_args_edit.toPlainText(),
            # "schedule_enable": self.schedule_enable.isChecked(),
            "command_display": self.command_display.toPlainText(),
            "start_hour": self.start_hour_spin.value(),
            "start_minute": self.start_minute_spin.value(),
            "stop_hour": self.stop_hour_spin.value(),
            "stop_minute": self.stop_minute_spin.value(),
        }
        try:
            config_file.parent.mkdir(parents=True, exist_ok=True)
            with open(config_file, 'w', encoding='utf-8') as f:
                json.dump(config, f, ensure_ascii=False, indent=2)
            self.statusBar().showMessage("配置已保存 ✓")
        except Exception as e:
            self.statusBar().showMessage(f"配置保存失败: {e}")
            self.append_log(f"配置保存失败: {e}")

    def _load_config(self):
        config = None
        for path in self._config_paths():
            if path.exists():
                try:
                    with open(path, 'r', encoding='utf-8') as f:
                        config = json.load(f)
                    break
                except Exception as e:
                    print(f"加载配置失败: {e}")
                    self.append_log(f"加载配置失败: {e}")
                    config = None

        if config is None:
            print("配置文件不存在.")
            return

        try:
            self.server_path_input.setText(config.get("server_path", ""))
            self.model_input.setText(config.get("model_path", ""))
            self.mmproj_input.setText(config.get("mmproj_path", ""))
            self.ip_edit.setText(config.get("ip", ""))
            self.port_spin.setText(config.get("port", ""))
            self.ctx_spin.setText(config.get("ctx_size", ""))
            self.gpu_spin.setText(config.get("gpu_layers", ""))
            self.threads_spin.setText(config.get("threads", ""))
            self.flash_attn_check.setChecked(config.get("flash_attn", False))
            self.extra_args_edit.setText(config.get("extra_args", ""))
            # self.schedule_enable.setChecked(config.get("schedule_enable", False))
            self.command_display.setText(config.get("command_display") or "")
            if config.get("start_hour") is not None:
                self.start_hour_spin.setValue(int(config.get("start_hour")))
            if config.get("start_minute") is not None:
                self.start_minute_spin.setValue(int(config.get("start_minute")))
            if config.get("stop_hour") is not None:
                self.stop_hour_spin.setValue(int(config.get("stop_hour")))
            if config.get("stop_minute") is not None:
                self.stop_minute_spin.setValue(int(config.get("stop_minute")))

            self.statusBar().showMessage("配置已加载")
        except Exception as e:
            print(f"加载配置失败: {e}")

    ## 日志输出
    def append_log(self, msg):
        """添加日志到输出窗口"""
        if msg:
            timestamp = datetime.now().strftime("%H:%M:%S")
            msg = f"[{timestamp}] {msg}"
            self.log_output.append(msg)

    # ── 系统托盘 ──────────────────────────────────────────────
    def _setup_tray(self):
        """Linux 桌面（如 GNOME）可能没有可用的系统托盘，此时关闭窗口即退出"""
        if not QSystemTrayIcon.isSystemTrayAvailable():
            self.tray_available = False
            self.statusBar().showMessage("就绪（未检测到系统托盘，关闭窗口将退出程序）")
            return

        tray_icon = QSystemTrayIcon(QIcon(str(ICON_PATH)), self)
        tray_icon.setToolTip("Llama.Runner")
        menu = QMenu()
        actions = [
            ("打开窗口", self.open_window),
            ("退出程序", self.quitExe),
        ]
        for text, func in actions:
            action = QAction(text, menu)
            action.triggered.connect(func)
            menu.addAction(action)
        tray_icon.setContextMenu(menu)
        tray_icon.show()
        tray_icon.activated.connect(self.iconActivated)
        self.tray_icon = tray_icon
        self.tray_available = True

    # 点击系统托盘图标 动作信号
    def iconActivated(self, reason):
        # 单击（Trigger）；双击（DoubleClick）
        if reason == QSystemTrayIcon.Trigger:
            self.open_window()

    ## 打开窗口
    def open_window(self):
        self.show()
        self.setWindowState(self.windowState() & ~Qt.WindowMinimized)
        self.activateWindow()
        self.raise_()

    ## 退出程序
    def quitExe(self):
        self._quit_app()

    def _quit_app(self):
        """停止服务并退出主程序"""
        self._save_config()
        self._stop_server()
        if self.tray_icon is not None:
            self.tray_icon.hide()
        app = QApplication.instance()
        if app is not None:
            app.quit()

    ## 重写窗口关闭, 防止关闭窗口，会退出主程序
    def closeEvent(self, event):
        """确保定时器和线程在窗口关闭时释放"""
        if not self.tray_available:
            # 没有系统托盘时，关闭窗口 = 退出程序
            self._quit_app()
            event.accept()
            return
        event.ignore()
        self.hide()


# 自定义工作线程类
class ServerWorker(QThread):
    """服务器工作线程"""
    status_signal = Signal(str)
    output_signal = Signal(str)
    run_finished_signal = Signal(bool)
    stop_finished_signal = Signal(bool)

    def __init__(self, cmd):
        super().__init__()
        self.cmd = cmd
        self.running = False
        self.process = None
        self._stop_requested = False

    def run(self):
        """启动服务器"""
        self.running = True
        self.status_signal.emit("正在启动 llama-server...")

        args = split_command(self.cmd)
        if not args:
            self.status_signal.emit("错误：启动命令为空")
            self.run_finished_signal.emit(False)
            return

        try:
            self.status_signal.emit(f"执行命令：{self.cmd}")

            kwargs = dict(
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                text=True,
                encoding="utf-8",
                errors="replace",
                bufsize=1,
            )
            if IS_WINDOWS:
                # GUI 程序下不弹出控制台窗口
                kwargs["creationflags"] = getattr(subprocess, "CREATE_NO_WINDOW", 0)
            else:
                # 独立进程组，便于整组终止（Linux/macOS）
                kwargs["start_new_session"] = True

            self.process = subprocess.Popen(args, **kwargs)

            # 停止请求可能发生在进程创建之前，这里补一次终止，避免残留孤儿进程
            if self._stop_requested or not self.running:
                self._terminate_process(self.process)
                self.run_finished_signal.emit(False)
                return

            # 监控进程输出
            while self.running and self.process.poll() is None:
                line = self.process.stdout.readline()
                if line:
                    self.output_signal.emit(line.strip())

            self.run_finished_signal.emit(self.process.returncode == 0)

        except FileNotFoundError:
            self.status_signal.emit(f"错误：未找到 llama-server 可执行文件：{args[0]}")
            self.run_finished_signal.emit(False)
        except PermissionError:
            self.status_signal.emit(f"错误：没有执行权限，请先执行 chmod +x {args[0]}")
            self.run_finished_signal.emit(False)
        except Exception as e:
            self.status_signal.emit(f"启动失败：{str(e)}")
            self.run_finished_signal.emit(False)

    @staticmethod
    def _terminate_process(process):
        """终止子进程：先温和终止，超时后强制结束"""
        if IS_WINDOWS:
            process.terminate()
            try:
                process.wait(timeout=5)
            except subprocess.TimeoutExpired:
                process.kill()
                process.wait(timeout=5)
        else:
            # 结束整个进程组，避免残留子进程
            try:
                os.killpg(os.getpgid(process.pid), signal.SIGTERM)
            except (ProcessLookupError, PermissionError, OSError):
                process.terminate()
            try:
                process.wait(timeout=5)
            except subprocess.TimeoutExpired:
                try:
                    os.killpg(os.getpgid(process.pid), signal.SIGKILL)
                except (ProcessLookupError, PermissionError, OSError):
                    process.kill()
                process.wait(timeout=5)

    def stop(self):
        """停止服务器"""
        self.running = False
        self._stop_requested = True
        process = self.process
        if not process:
            # 进程尚未创建，run() 会在创建后立即终止它
            return
        try:
            self._terminate_process(process)
            self.stop_finished_signal.emit(True)
        except Exception:
            self.stop_finished_signal.emit(False)


def main():
    # Qt 6 默认启用高 DPI 缩放，无需再设置 AA_UseHighDpiPixmaps（该属性已废弃）
    app = QApplication(sys.argv)
    app.setStyle("Fusion")
    app.setApplicationName("Llama.Runner")
    app.setApplicationDisplayName("Llama.Runner")
    app.setOrganizationName("Llama.Runner")
    window = LlamaRunnerWindow()
    window.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
