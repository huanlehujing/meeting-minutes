# 会议纪要工作流

把会议录音变成结构化纪要的手机端工具：手机浏览器（可添加到主屏幕当应用）录音或上传音频，电脑上的后台服务完成中文转写、说话人区分，再由大模型整理出议题、决议与待办。

## 功能

- 手机端网页应用：现场录音、上传音频、查看纪要与转写文本
- 中文语音转写：FunASR paraformer-zh，GPU 加速
- 说话人区分：FunASR cam++，输出「谁在什么时候说了什么」
- 结构化纪要：调用在线大模型，整理议题、要点、决议、待办与关键词
- 公网访问：cloudflared 隧道发布 HTTPS 网址，任意网络可用；带访问口令保护
- 任务记录：SQLite 保存每个任务的音频、状态、转写与纪要

## 架构

```mermaid
flowchart LR
    A[手机录音或上传音频] -->|HTTPS 隧道| B[电脑后台服务 FastAPI]
    B --> C[ffmpeg 转 16k 单声道]
    C --> D[FunASR 转写 + 说话人区分]
    D --> E[大模型生成结构化纪要]
    E --> F[SQLite 存档]
    F --> G[手机查看结果]
```

## 目录结构

```
meeting-minutes/
  config/            配置与密钥
  src/meeting_minutes/
    audio.py         ffmpeg 音频转换
    transcribe.py    FunASR 转写与说话人区分
    minutes.py       大模型生成纪要
    pipeline.py      处理流程编排
    store.py         SQLite 存储
    tunnel.py        cloudflared 隧道
    cli.py           命令行入口
    server/app.py    FastAPI 服务
    web/             手机端网页应用（PWA）
  scripts/           辅助脚本
  tests/             单元测试
```

## 环境要求

- Windows，Python 3.13，uv
- NVIDIA GPU（本机 RTX 5060 Laptop 8GB），PyTorch CUDA 12.8
- ffmpeg
- cloudflared（公网访问用）

## 安装

```bash
uv sync
```

## 配置

复制 `config/secrets.example.yaml` 为 `config/secrets.yaml`，或运行：

```bash
uv run minutes init-secrets
```

填入大模型 API Key 与手机访问口令。`config/config.yaml` 中可调整模型、设备与端口。

## 使用

启动服务（本机访问）：

```bash
uv run minutes serve
```

启动服务并开启公网隧道（手机任意网络访问，命令会打印公网网址）：

```bash
uv run minutes serve --tunnel
```

处理单个本地音频文件：

```bash
uv run minutes run path/to/audio.wav
```

手机打开网页后，点「添加到主屏幕」即可当作应用使用；首次进入需输入访问口令。

## 实测指标

2026-12-03 在 AliMeeting 真实会议数据上实测（本机 RTX 5060 Laptop 8GB）：

| 指标 | 数值 |
| --- | --- |
| 会议时长 | 26 分 14 秒 |
| 说话人数量（检出 / 参考） | 4 / 4 |
| 远场多人会议转写字准确率 | 57.2% |
| 远场多人会议说话人归属准确率 | 79.1% |
| 单人近讲录音转写字准确率 | 80.8% |
| 26 分钟会议转写耗时 | 103 秒（约 15 倍实时） |
| 完整流程（转写 + 纪要生成）耗时 | 约 2 分 40 秒 |

远场会议准确率主要受重叠发言影响：同一声道内多人同时讲话时只能转写其中一路，单人清晰录音的准确率明显更高。

## 设计要点

- 重活（转写、说话人区分）全部在电脑 GPU 上完成，手机只做界面与录音
- 音频先经 ffmpeg 统一转成 16kHz 单声道，兼容手机录音的 webm/opus 与数据集的多通道 wav
- 后台服务单工作线程串行处理任务，避免多任务争用显存
- 公网入口由 cloudflared 提供，服务本身只监听本机；访问口令以 Cookie 校验，未通过则接口返回 401
- 任务失败就地记录错误与状态，不做静默重试
