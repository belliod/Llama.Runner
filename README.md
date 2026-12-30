<br>
<p align="center">
  <a href="">
    <img width="80" height="80" src="icons/logo.svg">
    <h1 align="center"> Llama.Runner </h1>
  </a>
</p>



> 一个基于 PySide6 的 llama.cpp `llama-server` 图形化管理工具：通过可视化界面配置、启动、停止本地大语言模型推理服务，支持定时启停与系统托盘常驻。
>
> **跨平台：Windows / Linux Mint / Ubuntu / Debian / macOS**

## 项目简介

Llama.Runner 是 llama.cpp `llama-server` 的桌面 GUI 封装。用户无需记忆繁琐的命令行参数，只需在界面中选择 `llama-server` 与 `.gguf` 模型文件，配置 IP、端口、上下文长度、GPU 层数等参数，程序会自动拼装完整的启动命令，并支持一键启动/停止、实时查看日志、按计划时间自动启停服务。

<p align="center"><img src=icons/llama.runner.svg alt="Llama.Runner 界面截图" width="60%" height="60%" ></p>

## 功能特性

- 🖥️ **图形化配置**：自动生成完整的 `llama-server` 启动命令
- 📝 **命令可编辑**：生成的启动命令可在右侧手动微调
- ▶️ **一键启动 / 停止**：免去命令行操作
- ⏰ **定时启停**：每天指定时间自动启动/停止服务（支持跨天时间段）
- 📜 **实时日志输出**：带时间戳的日志窗口，错误信息一目了然
- 💾 **配置持久化**：自动保存至 `config/config.json`，重启后自动恢复
- 🖼️ **多模态支持**：可配置 mmproj 投影文件
- ⚡ **flash-attn 加速**：一键开启注意力加速
- 🧊 **系统托盘常驻**：关闭窗口不退出，定时任务照常执行
- 🐧 **原生 Linux 支持**：路径、字体、进程终止、托盘、桌面快捷方式全部适配 Linux Mint

## 运行环境

| 项目 | 要求 |
|---|---|
| 操作系统 | Windows 10+ / Linux Mint 21+ (Ubuntu 22.04+) / macOS 12+ |
| Python | 3.8+（建议 3.10 及以上） |
| GUI 框架 | PySide6 |
| 推理服务 | llama.cpp 的 `llama-server` 可执行文件（Linux 下通常无扩展名） |
| 模型 | 一个 `.gguf` 格式的模型文件 |

---

## 快速开始

### 🐧 Linux Mint（推荐）

**方式一：一键安装（自动创建桌面快捷方式）**

```bash
git clone https://github.com/belliod/Llama.Runner.git
cd Llama.Runner

# 安装程序 + 桌面快捷方式（同时安装系统依赖，需要 sudo）
bash install-linux.sh --with-deps

# 或仅安装程序与快捷方式（依赖需自行安装）
bash install-linux.sh
```

**方式二：手动安装依赖并运行**

```bash
sudo apt update
sudo apt install -y python3-pyside6 libxcb-cursor0

pip install -r requirements.txt   # 或使用系统包 python3-pyside6
bash run.sh
```

> 依赖说明：
> - `python3-pyside6`：官方打包的 PySide6（体积更小，推荐）；
> - `libxcb-cursor0`：Ubuntu 22.04+ / Mint 21+ 启动 Qt 程序时常见报错 `could not load the Qt platform plugin "xcb"` 的修复包；
> - 若使用 Wayland 出现同样报错，可执行 `sudo apt install libxcb-cursor0` 后重试，或用 `QT_QPA_PLATFORM=xcb ./run.sh` 强制 X11。

**方式三：打包成单文件可执行程序**

```bash
bash build-linux.sh
./dist/Llama.Runner
```

### 🪟 Windows

```powershell
pip install PySide6
python llama-runner.py
```

### 通用步骤

1. 准备 `llama-server` 可执行文件与 `.gguf` 模型文件；
2. 在左侧面板点击 **浏览...** 选择上述文件路径；
3. 点击 **▶ 启动服务**，右侧日志区会实时输出服务日志；
4. 服务启动后即可通过浏览器或 API 客户端访问（默认 `http://127.0.0.1:8080`）。

---

## 使用教程

### 1. 选择 llama-server 可执行文件

点击 **浏览...** 按钮，选择 `llama-server` 的路径。

- Windows：`llama-server.exe`
- Linux：通常就是 `llama-server`（无扩展名）。若提示没有执行权限，执行 `chmod +x /path/to/llama-server`

> Linux 下如果不确定位置，可用 `which llama-server` 查找。

### 2. 配置模型与运行参数

| 界面项 | 说明                                         | 生成的命令行参数 |
|---|--------------------------------------------|---|
| 模型路径 | 主模型 `.gguf` 文件                             | `-m <path>` |
| mmproj模型 | （可选）多模态投影文件                                | `--mmproj <path>` |
| IP 地址 | 监听地址，默认 `0.0.0.0`                          | `--host <ip>` |
| 端口号 | 服务端口，默认 `8080`                             | `--port <port>` |
| 上下文大小 | 上下文长度（token 数），默认 `32768`                  | `-c <n>` |
| GPU 层数 | 卸载到 GPU 的层数，留空则不传该参数                       | `-ngl <n>` |
| 并发数 | 同时处理的请求数（slots 数）                          | `--parallel <n>` |
| Flash Attn | 启用 flash-attention 加速                      | `--flash-attn on` |
| 额外参数 | 其它任意参数，如 `--alias "my-model-name" --mlock` | 原样追加 |

> 修改任意参数后，右侧"完整的启动命令"会自动重新生成。
> 路径中包含空格时会自动加引号，无需手工处理。

### 3. 检查 / 编辑启动命令

右侧面板会实时显示生成的完整命令。你也可以手动编辑命令框中的内容（例如增删参数），点击"启动服务"时将按命令框中的内容执行。

> ⚠️ 注意：手动编辑命令后，如果再修改左侧任一参数，命令框内容会被重新生成的命令覆盖。

### 4. 启动 / 停止服务

- 点击 **▶ 启动服务**：按命令框中的内容启动 `llama-server` 子进程，日志实时显示在右侧下方日志区。
- 点击 **■ 停止服务**：终止子进程（先优雅终止，5 秒无响应则强制结束；Linux 下会结束整个进程组，避免残留子进程）。
- 状态栏会显示当前状态（就绪 / 正在启动 / 运行中 / 未运行）。

### 5. 定时启停

1. 先在 **定时启/停设置** 中设置 **启动时间** 与 **停止时间**（时/分）。
2. 点击 **⌚️ 定时启停** 按钮启用定时任务。

启用后：

- 程序每 5 秒检查一次当前时间；
- 到达启动时间后自动启动服务，到达停止时间后自动停止服务；
- 支持跨天时间段（例如 23:30 启动、01:30 停止）；
- 勾选框为定时任务的**状态指示**（不可手动勾选）。启用定时后时间控件会被锁定，如需修改时间，请先手动启动/停止服务解除定时，修改后再重新点击"定时启停"。

### 6. 系统托盘

- 关闭主窗口时程序**不会退出**，而是隐藏到系统托盘继续运行（定时任务照常执行）。
- 单击托盘图标：重新打开主窗口。
- 右键托盘图标菜单：
  - **打开窗口**：重新显示主窗口；
  - **退出程序**：先停止服务，再完全退出程序。

> Linux 提示：GNOME 桌面需要安装「AppIndicator and KStatusNotifierItem Support」扩展才能显示托盘图标；
> 若系统确实没有托盘（如纯 KDE 已默认支持、KDE Plasma 通常没问题），程序会自动切换为"关闭窗口即退出"模式。

---

## 获取 llama-server

- **Windows**：从 [llama.cpp Releases](https://github.com/ggml-org/llama.cpp/releases) 下载 Windows 压缩包。
- **Linux Mint**：推荐直接下载官方预编译的 `llama-<版本>-bin-ubuntu-x64.zip`（Ubuntu 22.04/24.04 可直接运行于 Mint 21/22）；
  或使用发行版包：`sudo add-apt-repository ppa:ggml-org/llama.cpp && sudo apt update && sudo apt install llama-server`；
  或自行编译（需要 CMake 与 C++ 编译器）。

> Linux 使用 CUDA / Vulkan 加速时，请下载对应的 `cudart-llama-bin-linux-cuda-x64` 等版本，并确保驱动版本匹配。

## 获取模型

从 [Hugging Face](https://huggingface.co/) 或 [ModelScope](https://modelscope.cn/) 下载 `.gguf` 格式的量化模型（如 Qwen、Llama、DeepSeek 等系列的 GGUF 版本）。多模态模型还需对应的 mmproj 投影文件（如 `mmproj-model-f16.gguf`）。

## 配置文件

程序会自动将当前配置保存到 `config/config.json`（位于程序所在目录），下次启动时自动加载：

| 字段 | 说明 |
|---|---|
| `server_path` | llama-server 可执行文件路径 |
| `model_path` | 主模型文件路径 |
| `mmproj_path` | 多模态投影文件路径 |
| `ip` / `port` | 监听地址与端口 |
| `ctx_size` | 上下文大小 |
| `gpu_layers` | GPU 层数 |
| `threads` | 并发数 |
| `flash_attn` | 是否启用 flash-attn |
| `extra_args` | 额外参数 |
| `command_display` | 命令框当前内容 |
| `start_hour` / `start_minute` | 定时启动时间 |
| `stop_hour` / `stop_minute` | 定时停止时间 |

> 若程序安装在系统目录（无写权限），配置会自动保存到 `~/.config/llama-runner/config.json`。

## 下载发行版

- Windows 发行版：https://gitee.com/javen46/llama-runner/releases/tag/1.0
- Linux 版本可直接使用 `./build-linux.sh` 自行打包。

## 常见问题（FAQ）

**Q: 点击启动后日志提示"未找到 llama-server 可执行文件"？**

A: 说明路径无效或该文件不存在，请检查左侧"llama-server 路径"是否正确。

**Q: Linux 下提示 `没有执行权限`？**

A: 执行 `chmod +x /你的路径/llama-server` 赋予执行权限。

**Q: Linux 下启动报 `could not load the Qt platform plugin "xcb"`？**

A: 安装 `sudo apt install libxcb-cursor0`；若仍失败，执行 `sudo apt install libxcb-xinerama0 libxkbcommon-x11-0`。

**Q: Linux 托盘没有图标？**

A: GNOME 需要安装「AppIndicator and KStatusNotifierItem Support」扩展；无托盘环境程序会自动改为关闭窗口即退出。

**Q: 端口被占用怎么办？**

A: 修改端口号后重新启动服务；或先停止其它占用该端口的程序。

**Q: 关闭窗口后程序还在运行吗？**

A: 是的，窗口关闭只是隐藏到系统托盘，服务与定时任务继续运行。请通过托盘菜单"退出程序"完全退出。

**Q: 为什么"启用定时任务"勾选框无法手动勾选？**

A: 定时任务的启用通过 **⌚️ 定时启停** 按钮控制，勾选框仅作状态指示。

**Q: 启动后模型没有加载到 GPU？**

A: 请填写"GPU 层数"（如 `-ngl 999` 表示尽可能全部卸载到 GPU），并确保显卡驱动与 CUDA 环境正常。

## 项目结构

```
Llama.Runner/
├── llama-runner.py        # 主程序（PySide6 GUI，跨平台）
├── run.sh                 # Linux 启动脚本
├── install-linux.sh       # Linux 一键安装（创建桌面快捷方式）
├── build-linux.sh         # Linux 打包脚本（PyInstaller）
├── llama-runner.desktop   # Linux 桌面入口
├── requirements.txt       # Python 依赖
├── config/
│   └── config.json        # 配置持久化文件（自动生成）
├── tests/
│   └── smoke_test.py      # 跨平台冒烟测试（python tests/smoke_test.py）
├── icons/
│   ├── logo.svg           # 程序图标
│   └── llama.runner.svg   # 界面截图
├── README.md              # 中文说明文档
├── README.en.md           # 英文说明文档
└── LICENSE                # MIT
```

## 技术实现

- **GUI 框架**：PySide6（Qt for Python），Fusion 风格 + QSS 定制主题（主窗口为左右分栏：左侧参数配置，右侧命令与日志）
- **子进程管理**：`QThread` + `subprocess.Popen`，命令按平台解析为 argv 列表（引号路径安全），实时读取并转发标准输出到日志窗口
- **跨平台适配**：路径使用 `pathlib`；字体按平台探测（Windows 微软雅黑 / Linux Noto Sans CJK / macOS 苹方）；Linux 下使用独立进程组 + `killpg` 精确终止；配置目录不可写时回退到 `~/.config`
- **定时任务**：`QTimer` 每 5 秒检查一次时间窗口，自动调用启动/停止逻辑，支持跨天时间段
- **配置持久化**：JSON 文件读写（UTF-8 编码，`ensure_ascii=False`）

## 免责声明

本项目仅为 `llama-server` 的第三方图形化封装工具，与 llama.cpp 官方无直接关联。请遵守所使用的模型与 llama.cpp 的相应许可协议。

## License

[MIT](LICENSE) © 田俊伟 (Javen)
