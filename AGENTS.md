# 千问本地聊天项目运行指南

目标模型为 `qwen2.5:0.5b`，本机 Ollama 端口 11434，网页端口 8503。保留第一轮的模型回答，再把它和后续问题一并传入下一轮。

- 在含有 run.py 的目录运行 Python 3.10+。可按系统选择 python、py -3 或 python3。仅使用标准库，不需要 pip 安装步骤。
- 用户只说“运行项目”时，先执行 `python run.py demo`，核对输出及 output/results.json 中的 inference_complete。该命令会尝试使用已有本地模型，不会拉取权重。
- 明确要求实测时执行 `python run.py demo --models`。它会连续提问两轮，第二轮要求模型将第一轮的回答缩短为一句话。仅检查项目结构和网页接口时可运行 `python run.py check`。
- 用户要在本机打开网页时，使用 `python run.py serve`，保留服务进程并检查 http://127.0.0.1:8503/ 。无桌面可加 --no-browser。若在远程容器中运行，返回可供用户查看的报告，说明容器本机地址的访问范围。
- 需要首次部署时，确保执行环境已安装 Ollama。`python run.py setup` 或 serve 在缺少模型时会下载约 398 MB 的权重。先检查是否已有可用的本地模型。若用户只要求自检，不需要下载。
- 输出报告为 output/report.html 和 output/results.json。demo --models 退出码 2 表示推理环境未就绪，1 表示测试出错。报告推理成功须同时满足 inference_complete 为 true 和有两条实际问答。展示真实结果并明确区分接口验证、推理完成与答案准确性。
- 原 Windows 启动方式 start.bat 仍可使用。运行无需改动源文件。请勿上传模型、临时报告或个人文件。
