# 千问本地聊天系统 | Qwen2.5 0.5B

用 Python 和 Ollama 在本机 CPU 上运行千问，浏览器显示逐段生成的回答。支持多轮追问和新建对话。模型使用公开的预训练权重，项目实现了网页交互、对话上下文管理、本地推理调用和 CPU 模式检查。

## 用 Codex 运行

在 Codex 本地模式中打开含有 `run.py` 和 `AGENTS.md` 的项目文件夹。安装 Python 3.10 或以上版本以及 [Ollama](https://ollama.com/download)。本项目只使用 Python 标准库，无需安装 pip 依赖或配置 OpenAI API 密钥。

可以直接将以下任务发给 Codex。

> 阅读 AGENTS.md，运行 python run.py demo --models 检查真实的 CPU 推理。如果已成功，请展示回答并用 python run.py serve 启动网页。如果缺少模型，请先告诉我下载大小。

| 目的 | 终端命令 |
| --- | --- |
| 只检查程序，无需 Ollama | `python run.py check` |
| 准备缺少的模型，已有则复用 | `python run.py setup` |
| 自动演示，模型缺少时只报告自检结果 | `python run.py demo` |
| 验证真实 CPU 问答，缺少模型时返回非零状态 | `python run.py demo --models` |
| 启动[本机网页](http://127.0.0.1:8503/) | `python run.py serve` |
| 启动服务且不弹出浏览器 | `python run.py serve --no-browser` |

Windows 也可用 `py -3`，Linux 和 macOS 常用 `python3`。命令行和网页共用 `app.py` 与同一模型。启动网页或运行 setup 时，如缺少模型会联网下载约 398 MB。运行网页时保持终端打开，使用 Ctrl+C 退出。

### 演示与验收

演示会连续提问两轮，第二轮要求模型将第一轮的回答缩短为一句话。保留第一轮的模型回答，再把它和后续问题一并传入下一轮。 每次运行 check 或 demo 都会更新项目下的 `output/report.html` 与 `output/results.json`。可双击 HTML 查看本次记录，真实回复仍需人工核对。

- 自检会启动临时的本机网页服务，验证主页、请求来源和对话历史格式及输入限制。临时服务在检查结束后关闭。
- 只有收到两次完整的非空模型回复并通过 CPU 分配检查，结果文件中的 `inference_complete` 才为 `true`。自检通过无法证明模型已运行。
- 若在 Codex 云端运行，工作容器需要能访问自身的本机端口。云端的 127.0.0.1 指向容器本身。仅在学生电脑上安装的 Ollama 无法直接供云端使用。没有模型时可运行 check。要验证问答，请在已安装 Ollama 的电脑上用本地模式运行，或在资源充足、已配置 Ollama 的独立环境中运行。
- 不要提交 output、缓存、模型权重或个人文件。

## 在 Windows 上运行

1. 安装 [Python 3.10 或更高版本](https://www.python.org/downloads/windows/) 和 [Ollama](https://ollama.com/download/windows)，打开 Ollama。程序只用 Python 标准库，无需安装额外的 Python 包。
2. 在本仓库点击 **Code → Download ZIP**，完整解压。
3. 双击 **start.bat**，保持终端窗口打开。首次启动会联网下载 [qwen2.5:0.5b](https://ollama.com/library/qwen2.5:0.5b) 模型。已有该模型时会跳过下载。
4. 等终端显示 CPU 模式已确认后，浏览器会自动打开 [本机聊天页面](http://127.0.0.1:8503/)。只有启动程序的电脑能通过这个地址访问。

也可以用 TRAE 打开包含 app.py 的文件夹，在 PowerShell 中执行以下命令。

```powershell
.\start.bat
```

## 验证功能

| 操作 | 核对内容 |
| --- | --- |
| 输入“请用三句话介绍人工智能”，按 Enter | 网页逐段显示回答 |
| 继续输入“把刚才的回答压缩成一句话” | 检查回答是否延续上一个话题 |
| 点击“新建对话” | 可以开始独立对话 |
| 另开 PowerShell 执行 `ollama ps` | 查看模型行的 PROCESSOR 是否显示 `100% CPU` |

CPU 模式指模型完全加载在系统内存中。任务管理器中 CPU 的实时使用率会随计算量变化。

## 代码结构

| 文件 | 功能 |
| --- | --- |
| app.py | 启动本地 HTTP 服务，调用 Ollama 接口，检查 CPU 模式并转发模型输出 |
| index.html | 聊天页面、输入控件、当前页面的会话管理和流式显示 |
| start.bat | 在 Windows 下查找 Python 并启动服务 |

网页把问题和最近的上下文发送给本机 Python 服务。服务通过本机 11434 端口调用 Ollama 的 `/api/chat`，设置 `num_gpu=0`，并在发送聊天内容前通过 `/api/ps` 检查模型的 `size_vram` 是否为 0。会话保留在当前页面，刷新或关闭后会丢失。单次提问上限为 1200 个字符，较长的对话会截取最近的部分作为上下文。小模型可能回答错误，请自行核实重要信息。

## 排查与退出

- 下载失败时，检查网络并执行 `ollama pull qwen2.5:0.5b`，完成后重新启动。
- CPU 模式检查失败时，先关闭使用同一模型的其他界面，执行 `ollama stop qwen2.5:0.5b`，再重新启动。
- 如果 8503 端口已被占用，检查是否已经启动过本程序。请通过启动脚本打开网页，直接打开 HTML 文件无法连接后端。
- 在启动服务的终端按 Ctrl+C 结束网页服务。要立即卸载模型，可另开终端执行 `ollama stop qwen2.5:0.5b`。
