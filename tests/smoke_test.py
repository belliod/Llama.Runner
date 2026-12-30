#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Llama.Runner 跨平台冒烟测试

不依赖 pytest，直接运行：
    python tests/smoke_test.py

覆盖点：
  1. 命令行解析（引号路径、Windows 反斜杠、POSIX 单引号）
  2. 路径加引号
  3. GUI 能否正常构建（离屏模式）
  4. 配置读写往返
  5. 定时启停窗口（含跨天时段）
  6. 子进程启动 / 日志抓取 / 终止
"""
import importlib.util
import json
import os
import subprocess
import sys
import tempfile
import time
from datetime import datetime as real_datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
APP_FILE = ROOT / "llama-runner.py"

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")


def load_module():
    spec = importlib.util.spec_from_file_location("llama_runner", APP_FILE)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)

    # 把配置路径重定向到临时目录，避免污染仓库里的 config/config.json
    tmp = Path(tempfile.mkdtemp(prefix="llama-runner-test-"))
    module.CONFIG_FILE = tmp / "config" / "config.json"
    module.FALLBACK_CONFIG_FILE = tmp / "fallback" / "config.json"
    module.TEST_TMP_DIR = tmp
    return module


def check(label, condition, detail=""):
    status = "PASS" if condition else "FAIL"
    print(f"[{status}] {label}" + (f"  -> {detail}" if detail and not condition else ""))
    if not condition:
        check.failures += 1


check.failures = 0


def test_split_command(mod):
    cmd = mod.split_command('/usr/bin/llama-server -m /data/models/qwen.gguf')
    check("split_command: 基础拆分",
          cmd == ['/usr/bin/llama-server', '-m', '/data/models/qwen.gguf'], str(cmd))

    cmd = mod.split_command('"C:\\Program Files\\llama-server.exe" -m "C:\\models\\a.gguf"')
    check("split_command: Windows 带空格路径",
          cmd == ['C:\\Program Files\\llama-server.exe', '-m', 'C:\\models\\a.gguf'], str(cmd))

    cmd = mod.split_command('--alias "my model" --mlock')
    check("split_command: 带引号的参数值",
          cmd == ['--alias', 'my model', '--mlock'], str(cmd))

    if sys.platform.startswith("win"):
        # Windows 命令行不把单引号当作引号
        expected = ['/opt/llama/llama-server', '-m', "'/models/my", "model.gguf'"]
    else:
        expected = ['/opt/llama/llama-server', '-m', '/models/my model.gguf']
    cmd = mod.split_command("/opt/llama/llama-server -m '/models/my model.gguf'")
    check("split_command: 单引号按平台规则处理", cmd == expected, str(cmd))

    check("split_command: 空命令", mod.split_command("   ") == [])


def test_quote_path(mod):
    check("quote_path: 含空格加引号", mod.quote_path("/data/my models/a.gguf") == '"/data/my models/a.gguf"')
    check("quote_path: 无空格保持原样", mod.quote_path("/data/a.gguf") == "/data/a.gguf")


def test_gui_and_config(mod):
    from PySide6.QtWidgets import QApplication

    app = QApplication.instance() or QApplication([])

    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        mod.CONFIG_FILE = tmp / "config" / "config.json"
        mod.FALLBACK_CONFIG_FILE = tmp / "fallback" / "config.json"

        window = mod.LlamaRunnerWindow()
        check("GUI: 主窗口构建成功", window is not None)
        check("GUI: 标题正确", window.windowTitle() == "Llama.Runner", window.windowTitle())
        check("GUI: 字体可用", bool(mod.ui_font_family()), mod.ui_font_family())

        window.server_path_input.setText("/opt/llama/llama-server")
        window.model_input.setText("/models/test.gguf")
        window.ip_edit.setText("127.0.0.1")
        window.port_spin.setText("9090")
        window.ctx_spin.setText("4096")
        window.gpu_spin.setText("999")
        window.threads_spin.setText("4")
        window.flash_attn_check.setChecked(True)
        window.extra_args_edit.setPlainText('--alias "demo model" --mlock')
        window._update_command_display()

        generated = window.command_display.toPlainText()
        check("命令生成: 含模型路径", '-m /models/test.gguf' in generated, generated)
        check("命令生成: 含 mmproj 跳过", '--mmproj' not in generated, generated)
        check("命令生成: 含 flash-attn", '--flash-attn on' in generated, generated)
        check("命令生成: 额外参数保留", '--alias "demo model" --mlock' in generated, generated)

        window._save_config()
        check("配置: 文件已生成", mod.CONFIG_FILE.exists(), str(mod.CONFIG_FILE))
        if mod.CONFIG_FILE.exists():
            data = json.loads(mod.CONFIG_FILE.read_text(encoding="utf-8"))
            check("配置: 内容正确",
                  data.get("server_path") == "/opt/llama/llama-server"
                  and data.get("port") == "9090"
                  and data.get("flash_attn") is True, str(data))

            window2 = mod.LlamaRunnerWindow()
            check("配置: 重新加载生效", window2.port_spin.text() == "9090", window2.port_spin.text())
            window2.deleteLater()

        window.deleteLater()
        app.processEvents()


def test_schedule(mod):
    from PySide6.QtWidgets import QApplication

    app = QApplication.instance() or QApplication([])
    window = mod.LlamaRunnerWindow()
    window.schedule_timer.stop()  # 定时器交给测试自己控制，避免干扰断言

    started = []
    window.run_server = lambda: started.append(True)

    # 用假时钟控制时间
    class FakeDatetime:
        @staticmethod
        def now():
            return real_datetime(2026, 1, 1, 0, 30)

    mod.datetime = FakeDatetime
    window.schedule_enable.setChecked(True)
    window.start_hour_spin.setValue(23)
    window.start_minute_spin.setValue(30)
    window.stop_hour_spin.setValue(1)
    window.stop_minute_spin.setValue(30)
    started.clear()
    window._check_schedule()
    check("定时: 跨天时段内应启动 (00:30 属于 23:30-01:30)", len(started) == 1, f"started={len(started)}")

    # 跨天时段外：服务正在运行时应被停止
    class FakeDatetime2:
        @staticmethod
        def now():
            return real_datetime(2026, 1, 1, 2, 0)

    mod.datetime = FakeDatetime2
    sleep_cmd = '"{}" -u -c "import time; time.sleep(60)"'.format(sys.executable)
    worker = mod.ServerWorker(cmd=sleep_cmd)
    worker.start()
    # 等待线程真正跑起来，避免 isRunning() 的启动竞态
    deadline = time.time() + 5
    while time.time() < deadline and not worker.isRunning():
        app.processEvents()
        time.sleep(0.02)
    window.worker = worker
    window._check_schedule()
    check("定时: 跨天时段外应停止运行中的服务 (02:00)", not worker.isRunning())

    # 普通同日时段
    class FakeDatetime3:
        @staticmethod
        def now():
            return real_datetime(2026, 1, 1, 12, 0)

    mod.datetime = FakeDatetime3
    window.start_hour_spin.setValue(8)
    window.start_minute_spin.setValue(0)
    window.stop_hour_spin.setValue(20)
    window.stop_minute_spin.setValue(0)
    started.clear()
    window._check_schedule()
    check("定时: 同日时段内应启动 (12:00)", len(started) == 1, f"started={len(started)}")

    window.deleteLater()
    app.processEvents()


def test_worker(mod):
    from PySide6.QtWidgets import QApplication
    from PySide6.QtCore import QEventLoop

    app = QApplication.instance() or QApplication([])

    script = "import time,sys; print('llama-runner-smoke-ok'); sys.stdout.flush(); time.sleep(30)"
    cmd = '"{}" -u -c "{}"'.format(sys.executable, script)

    worker = mod.ServerWorker(cmd=cmd)
    lines = []
    worker.output_signal.connect(lines.append)

    worker.start()
    deadline = time.time() + 10
    while time.time() < deadline and not any('llama-runner-smoke-ok' in l for l in lines):
        app.processEvents()
        time.sleep(0.05)

    check("子进程: 已捕获输出", any('llama-runner-smoke-ok' in l for l in lines), str(lines))
    check("子进程: 仍在运行", worker.isRunning())

    worker.stop()
    deadline = time.time() + 10
    while time.time() < deadline and worker.isRunning():
        app.processEvents()
        time.sleep(0.05)
    check("子进程: 已终止", not worker.isRunning())
    if worker.isRunning():
        worker.wait(5000)


def pid_alive(pid):
    """判断进程是否仍然存活（跨平台）"""
    if os.name == "nt":
        out = subprocess.run(["tasklist", "/FI", f"PID eq {pid}", "/NH"],
                             capture_output=True, text=True).stdout
        return str(pid) in out
    try:
        os.kill(pid, 0)
        return True
    except OSError:
        return False


def test_worker_stop_race(mod):
    """启动后立刻停止：不能留下孤儿进程"""
    from PySide6.QtWidgets import QApplication

    app = QApplication.instance() or QApplication([])
    tmp = Path(tempfile.mkdtemp(prefix="llama-runner-race-"))
    pid_file = tmp / "child.pid"

    script = (
        "import os,time;"
        f"open(r'{pid_file}','w').write(str(os.getpid()));"
        "time.sleep(60)"
    )
    cmd = '"{}" -u -c "{}"'.format(sys.executable, script)

    worker = mod.ServerWorker(cmd=cmd)
    worker.start()
    worker.stop()          # 立即停止（很可能早于子进程创建）
    worker.wait(15000)
    app.processEvents()

    check("子进程: 立即停止后线程已结束", not worker.isRunning())

    if pid_file.exists():
        pid = int(pid_file.read_text().strip())
        time.sleep(0.5)
        check("子进程: 立即停止后无孤儿进程残留", not pid_alive(pid), f"pid={pid} 仍存活")
    else:
        check("子进程: 立即停止后无孤儿进程残留", True, "子进程未真正创建，跳过 PID 校验")


def main():
    print(f"Python: {sys.version.split()[0]}  平台: {sys.platform}")
    mod = load_module()
    test_split_command(mod)
    test_quote_path(mod)
    test_gui_and_config(mod)
    test_schedule(mod)
    test_worker(mod)
    test_worker_stop_race(mod)

    print()
    if check.failures:
        print(f"❌ 共 {check.failures} 项失败")
        return 1
    print("✅ 全部通过")
    return 0


if __name__ == "__main__":
    sys.exit(main())
