<br>
<p align="center">
  <a href="">
    <img width="80" height="80" src="icons/logo.svg">
    <h1 align="center"> Llama.Runner </h1>
  </a>
</p>



> A PySide6-based graphical manager for the llama.cpp `llama-server`: configure, start and stop a local LLM inference service from a GUI, with scheduled start/stop and system-tray residency.
>
> **Cross-platform: Windows / Linux Mint / Ubuntu / Debian / macOS**

## Overview

Llama.Runner is a desktop GUI wrapper around llama.cpp `llama-server`. No need to memorize long command lines: pick the `llama-server` binary and a `.gguf` model, set the IP, port, context size and GPU layers, and the tool assembles the full launch command for you — with one-click start/stop, live logs, and scheduled automatic start/stop.

<p align="center"><img src=icons/llama.runner.svg alt="Llama.Runner UI screenshot" width="60%" height="60%" ></p>

## Features

- 🖥️ **Visual configuration** — the complete `llama-server` command is generated automatically
- 📝 **Editable command** — fine-tune the generated command by hand
- ▶️ **One-click start / stop** — no more command-line juggling
- ⏰ **Scheduled start/stop** — run the service only during your chosen hours (cross-midnight supported)
- 📜 **Live log output** — timestamped logs, errors at a glance
- 💾 **Persistent configuration** — saved to `config/config.json`, restored on next launch
- 🖼️ **Multimodal support** — configure an mmproj projector file
- ⚡ **flash-attn toggle** — enable flash-attention acceleration in one click
- 🧊 **System tray residency** — closing the window keeps the service and the scheduler alive
- 🐧 **First-class Linux support** — paths, fonts, process termination, tray and desktop entry all handled for Linux Mint

## Requirements

| Item | Requirement |
|---|---|
| OS | Windows 10+ / Linux Mint 21+ (Ubuntu 22.04+) / macOS 12+ |
| Python | 3.8+ (3.10+ recommended) |
| GUI toolkit | PySide6 |
| Runtime | the llama.cpp `llama-server` binary (usually without a file extension on Linux) |
| Model | one `.gguf` model file |

---

## Quick start

### 🐧 Linux Mint (recommended)

**Option 1 — one-click install (creates a desktop entry)**

```bash
git clone https://github.com/belliod/Llama.Runner.git
cd Llama.Runner

# install the app + desktop entry, and pull system dependencies (requires sudo)
bash install-linux.sh --with-deps

# or install only the app and the desktop entry
bash install-linux.sh
```

**Option 2 — install dependencies manually and run**

```bash
sudo apt update
sudo apt install -y python3-pyside6 libxcb-cursor0

pip install -r requirements.txt   # or rely on the system python3-pyside6 package
bash run.sh
```

> Dependency notes:
> - `python3-pyside6` — the official PySide6 package (smaller, recommended);
> - `libxcb-cursor0` — fixes the common `could not load the Qt platform plugin "xcb"` error on Ubuntu 22.04+ / Mint 21+;
> - on Wayland, if the same error appears, install `libxcb-cursor0` or force X11 with `QT_QPA_PLATFORM=xcb ./run.sh`.

**Option 3 — build a single-file executable**

```bash
bash build-linux.sh
./dist/Llama.Runner
```

### 🪟 Windows

```powershell
pip install PySide6
python llama-runner.py
```

### Common steps

1. Prepare the `llama-server` binary and a `.gguf` model;
2. Use **Browse...** in the left panel to pick both paths;
3. Click **▶ Start service** and watch the live log on the right;
4. The service is reachable at `http://127.0.0.1:8080` by default.

---

## Usage

### 1. Pick the llama-server binary

Click **Browse...** and select the binary.

- Windows: `llama-server.exe`
- Linux: usually just `llama-server` (no extension). If it is not executable, run `chmod +x /path/to/llama-server`.

> Use `which llama-server` to locate it on Linux.

### 2. Configure the model and runtime parameters

| Field | Description | Generated argument |
|---|---|---|
| Model path | main `.gguf` file | `-m <path>` |
| mmproj model | (optional) multimodal projector | `--mmproj <path>` |
| IP address | listen address, default `0.0.0.0` | `--host <ip>` |
| Port | service port, default `8080` | `--port <port>` |
| Context size | context length in tokens, default `32768` | `-c <n>` |
| GPU layers | layers offloaded to the GPU, empty = not passed | `-ngl <n>` |
| Parallel | number of concurrent slots | `--parallel <n>` |
| Flash Attn | enable flash-attention | `--flash-attn on` |
| Extra args | anything else, e.g. `--alias "my-model-name" --mlock` | appended verbatim |

> Any change on the left regenerates the command on the right.
> Paths containing spaces are quoted automatically.

### 3. Review / edit the command

The right panel shows the full command live. You may edit it by hand (add or remove arguments); the edited text is what gets executed. Note that editing a left-hand field afterwards overwrites your manual edits.

### 4. Start / stop the service

- **▶ Start service** — launches `llama-server` as a child process and streams its output into the log pane.
- **■ Stop service** — terminates it gracefully (5 s grace period, then force kill). On Linux the whole process group is signalled, so no orphaned children remain.
- The status bar shows the current state.

### 5. Scheduled start/stop

1. Set the **start** and **stop** time in the *Scheduled start/stop* group.
2. Press **⌚️ 定时启停** to arm the scheduler.

Once armed the app checks the clock every 5 seconds, starts the service at the start time, stops it at the stop time, and handles windows that cross midnight (e.g. start 23:30, stop 01:30). The checkbox is a status indicator only — it cannot be ticked manually.

### 6. System tray

- Closing the window hides the app to the tray; the service and the scheduler keep running.
- Single-click the tray icon to bring the window back.
- Right-click the tray icon for **Open window** / **Quit**.

> On Linux, GNOME needs the "AppIndicator and KStatusNotifierItem Support" extension for tray icons. Where no tray exists at all, the app automatically switches to "closing the window quits the app".

---

## Getting llama-server

- **Windows**: download the Windows build from [llama.cpp Releases](https://github.com/ggml-org/llama.cpp/releases).
- **Linux Mint**: grab the official prebuilt `llama-<version>-bin-ubuntu-x64.zip` (runs on Mint 21/22);
  or use the distribution package: `sudo add-apt-repository ppa:ggml-org/llama.cpp && sudo apt update && sudo apt install llama-server`;
  or build it yourself (CMake + a C++ compiler).

> For CUDA / Vulkan acceleration on Linux, download the matching build (`cudart-llama-bin-linux-cuda-x64`, …) and make sure the driver version matches.

## Getting a model

Download a quantized `.gguf` model from [Hugging Face](https://huggingface.co/) or [ModelScope](https://modelscope.cn/) (Qwen, Llama, DeepSeek …). Multimodal models also need the matching mmproj file (e.g. `mmproj-model-f16.gguf`).

## Configuration file

The current settings are stored in `config/config.json` next to the program and restored on the next launch:

| Key | Description |
|---|---|
| `server_path` | path to the llama-server binary |
| `model_path` | main model file |
| `mmproj_path` | multimodal projector file |
| `ip` / `port` | listen address and port |
| `ctx_size` | context size |
| `gpu_layers` | GPU layer count |
| `threads` | parallel slots |
| `flash_attn` | enable flash-attn |
| `extra_args` | extra arguments |
| `command_display` | current command box content |
| `start_hour` / `start_minute` | scheduled start time |
| `stop_hour` / `stop_minute` | scheduled stop time |

> If the program lives in a read-only location, the configuration falls back to `~/.config/llama-runner/config.json`.

## FAQ

**"llama-server executable not found" in the log**
The path is wrong or the file does not exist — check the *llama-server path* field.

**"Permission denied" on Linux**
Run `chmod +x /path/to/llama-server`.

**`could not load the Qt platform plugin "xcb"` on Linux**
Install `sudo apt install libxcb-cursor0`; if it persists also install `libxcb-xinerama0 libxkbcommon-x11-0`.

**No tray icon on Linux**
GNOME requires the "AppIndicator and KStatusNotifierItem Support" extension. Without a tray the app quits when the window is closed.

**Port already in use**
Change the port and restart, or stop whatever else is bound to it.

**Does the service keep running after I close the window?**
Yes — the window is only hidden to the tray. Use the tray menu to quit the app.

**The "enable scheduled task" checkbox cannot be ticked**
Scheduling is armed with the **⌚️ 定时启停** button; the checkbox is an indicator only.

**The model does not load onto the GPU**
Set the GPU layer count (e.g. `-ngl 999`) and check that the driver and CUDA runtime are correct.

## Project layout

```
Llama.Runner/
├── llama-runner.py        # main application (PySide6 GUI, cross-platform)
├── run.sh                 # Linux launcher
├── install-linux.sh       # Linux one-click installer (creates desktop entry)
├── build-linux.sh         # Linux packaging script (PyInstaller)
├── llama-runner.desktop   # Linux desktop entry
├── requirements.txt       # Python dependencies
├── config/
│   └── config.json        # persisted configuration (generated)
├── tests/
│   └── smoke_test.py      # cross-platform smoke test (python tests/smoke_test.py)
├── icons/
│   ├── logo.svg           # application icon
│   └── llama.runner.svg   # UI screenshot
├── README.md              # Chinese documentation
├── README.en.md           # English documentation
└── LICENSE                # MIT
```

## Implementation notes

- **GUI**: PySide6 with the Fusion style plus a custom QSS theme (two-pane layout: parameters on the left, command and logs on the right).
- **Process management**: `QThread` + `subprocess.Popen`; the command is parsed into an argv list per platform (quoted paths are safe), and stdout is streamed into the log pane.
- **Cross-platform**: paths via `pathlib`; the UI font is probed per platform (Microsoft YaHei / Noto Sans CJK / PingFang SC); on Linux the child runs in its own process group and is terminated with `killpg`; a read-only install directory falls back to `~/.config`.
- **Scheduler**: a `QTimer` checks the clock every 5 seconds and drives start/stop automatically, including windows that cross midnight.
- **Persistence**: JSON written with UTF-8 and `ensure_ascii=False`.

## Disclaimer

This project is an unofficial third-party GUI wrapper for `llama-server` and is not affiliated with llama.cpp. Please respect the licenses of the models and of llama.cpp that you use.

## License

[MIT](LICENSE) © 田俊伟 (Javen)
