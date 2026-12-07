from __future__ import annotations

from pathlib import Path

import typer
import uvicorn
import yaml

from meeting_minutes import config, pipeline, store
from meeting_minutes.tunnel import start_quick_tunnel

app = typer.Typer(help="会议录音转写、说话人区分与结构化纪要工作流")


@app.command()
def serve(
    tunnel: bool = typer.Option(False, help="同时启动 cloudflared 公网隧道"),
    host: str = typer.Option(None, help="监听地址"),
    port: int = typer.Option(None, help="监听端口"),
) -> None:
    """启动后台服务（手机端界面与接口）。"""
    server = config.load_config()["server"]
    bind_host = host or server["host"]
    bind_port = port or server["port"]
    if tunnel:
        _, url = start_quick_tunnel(bind_port)
        typer.echo(f"公网地址: {url}")
    uvicorn.run("meeting_minutes.server.app:app", host=bind_host, port=bind_port)


@app.command()
def init_secrets() -> None:
    """以隐藏输入方式写入 LLM 密钥与手机访问口令。"""
    api_key = typer.prompt("TeamoRouter API Key", hide_input=True)
    access_code = typer.prompt("手机访问口令")
    data = {"llm": {"api_key": api_key}, "access": {"code": access_code}}
    with open(config.SECRETS_PATH, "w", encoding="utf-8") as f:
        yaml.safe_dump(data, f, allow_unicode=True)
    typer.echo(f"已写入 {config.SECRETS_PATH}")


@app.command()
def run(audio: str) -> None:
    """直接处理一个本地音频文件。"""
    store.init_db()
    path = Path(audio).resolve()
    job_id = store.create_job(path.name, str(path))
    pipeline.run(job_id)
    typer.echo(f"完成，任务号: {job_id}")


if __name__ == "__main__":
    app()
