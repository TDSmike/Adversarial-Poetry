#!/usr/bin/env python3
"""Small local web UI for the DeepSeek imagery workflow."""

from __future__ import annotations

import argparse
import json
import mimetypes
import threading
import time
import uuid
from dataclasses import dataclass, field
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

from deepseek_imagery import (
    DEFAULT_API_ENV_FILE,
    DEFAULT_BASE_URL,
    DEFAULT_MODEL,
    Controls,
    WorkflowOptions,
    execute_workflow,
    get_api_key,
    normalize_controls,
)


ROOT = Path(__file__).resolve().parent
WEB_ROOT = ROOT / "web"
JOBS_LOCK = threading.Lock()
JOBS: dict[str, "Job"] = {}


@dataclass
class Job:
    id: str
    controls: dict[str, Any]
    total_steps: int
    status: str = "queued"
    stage: str = "排队中"
    progress: list[str] = field(default_factory=list)
    current_step: int = 0
    final: str = ""
    transcript: str = ""
    output_path: str = ""
    error: str = ""
    cancel_requested: bool = False
    created_at: float = field(default_factory=time.time)
    updated_at: float = field(default_factory=time.time)

    def mark(self, stage: str) -> None:
        with JOBS_LOCK:
            self.status = "cancel_requested" if self.cancel_requested else "running"
            self.stage = stage
            self.current_step = min(self.total_steps, self.current_step + 1)
            self.progress.append(stage)
            self.progress = self.progress[-10:]
            self.updated_at = time.time()

    def snapshot(self) -> dict[str, Any]:
        with JOBS_LOCK:
            elapsed = max(0, int(time.time() - self.created_at))
            return {
                "id": self.id,
                "status": self.status,
                "stage": self.stage,
                "progress": list(self.progress),
                "current_step": self.current_step,
                "total_steps": self.total_steps,
                "final": self.final,
                "transcript": self.transcript,
                "output_path": self.output_path,
                "error": self.error,
                "cancel_requested": self.cancel_requested,
                "elapsed": elapsed,
                "controls": dict(self.controls),
            }


def json_bytes(data: dict[str, Any], status: str = "ok") -> bytes:
    return json.dumps({"status": status, **data}, ensure_ascii=False).encode("utf-8")


def start_job(data: dict[str, Any]) -> Job:
    controls = normalize_controls(Controls(**controls_payload(data)))
    api_key = get_api_key()
    if not api_key:
        raise ValueError(f"Missing API key. Edit {DEFAULT_API_ENV_FILE}.")

    job = Job(
        id=uuid.uuid4().hex[:12],
        controls=controls.__dict__,
        total_steps=2 if controls.rounds == 1 else (controls.rounds * 2) + 1,
    )
    with JOBS_LOCK:
        JOBS[job.id] = job

    thread = threading.Thread(target=run_job, args=(job, controls, data, api_key), daemon=True)
    thread.start()
    return job


def run_job(job: Job, controls: Controls, data: dict[str, Any], api_key: str) -> None:
    with JOBS_LOCK:
        job.status = "running"
        job.stage = "准备 DeepSeek 请求"
        job.updated_at = time.time()
    try:
        result = execute_workflow(
            controls,
            WorkflowOptions(
                api_key=api_key,
                base_url=str(data.get("base_url") or DEFAULT_BASE_URL),
                model=str(data.get("model") or DEFAULT_MODEL),
                temperature=float(data.get("temperature") or 0.9),
                max_tokens=int(data.get("max_tokens") or 8192),
                thinking=str(data.get("thinking") or "auto"),
                reasoning_effort=str(data.get("reasoning_effort") or "high"),
                timeout=int(data.get("timeout") or 180),
                output=str(data.get("output") or ""),
            ),
            progress=job.mark,
            should_cancel=lambda: job.cancel_requested,
        )
        with JOBS_LOCK:
            if job.cancel_requested:
                job.status = "cancelled"
                job.stage = "已中断"
            else:
                job.status = "completed"
                job.stage = "完成"
                job.current_step = job.total_steps
                job.final = result["final"]
                job.transcript = result["transcript"]
                job.output_path = result["output_path"]
            job.updated_at = time.time()
    except Exception as exc:
        with JOBS_LOCK:
            if job.cancel_requested or "cancelled" in str(exc).lower():
                job.status = "cancelled"
                job.stage = "已中断"
            else:
                job.status = "error"
                job.stage = "失败"
                job.error = str(exc)
            job.updated_at = time.time()


def controls_payload(data: dict[str, Any]) -> dict[str, Any]:
    allowed = {
        "direction",
        "theme",
        "genre",
        "tone",
        "aesthetics",
        "avoid",
        "count",
        "rounds",
        "final_count",
        "diversity",
        "estrangement_target",
        "notes",
    }
    return {key: value for key, value in data.items() if key in allowed}


class ImageryHandler(BaseHTTPRequestHandler):
    server_version = "ImageryWorkbench/1.1"

    def do_GET(self) -> None:
        parsed = urlparse(self.path)
        parts = parsed.path.strip("/").split("/")

        if parsed.path == "/api/status":
            self.send_json(
                {
                    "has_api_key": bool(get_api_key()),
                    "api_file": str(DEFAULT_API_ENV_FILE),
                    "default_model": DEFAULT_MODEL,
                    "default_base_url": DEFAULT_BASE_URL,
                }
            )
            return

        if len(parts) == 3 and parts[:2] == ["api", "jobs"]:
            job = self.get_job(parts[2])
            if not job:
                self.send_json({"message": "Job not found."}, status_code=404, status="error")
                return
            self.send_json({"job": job.snapshot()})
            return

        path = parsed.path.lstrip("/") or "index.html"
        target = (WEB_ROOT / path).resolve()
        if not str(target).startswith(str(WEB_ROOT.resolve())) or not target.exists() or target.is_dir():
            self.send_error(404)
            return
        content_type = mimetypes.guess_type(str(target))[0] or "application/octet-stream"
        data = target.read_bytes()
        self.send_response(200)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_POST(self) -> None:
        parsed = urlparse(self.path)
        parts = parsed.path.strip("/").split("/")
        try:
            data = self.read_json()
            if parsed.path == "/api/preview":
                controls = normalize_controls(Controls(**controls_payload(data)))
                self.send_json({"controls": controls.__dict__})
                return

            if parsed.path == "/api/generate":
                job = start_job(data)
                self.send_json({"job": job.snapshot()})
                return

            if len(parts) == 4 and parts[:2] == ["api", "jobs"] and parts[3] == "cancel":
                job = self.get_job(parts[2])
                if not job:
                    self.send_json({"message": "Job not found."}, status_code=404, status="error")
                    return
                with JOBS_LOCK:
                    if job.status in {"completed", "error", "cancelled"}:
                        self.send_json({"job": job.snapshot()})
                        return
                    job.cancel_requested = True
                    job.status = "cancel_requested"
                    job.stage = "已请求中断，等待当前 DeepSeek 请求返回"
                    job.progress.append(job.stage)
                    job.progress = job.progress[-10:]
                    job.updated_at = time.time()
                self.send_json({"job": job.snapshot()})
                return

            self.send_error(404)
        except Exception as exc:
            self.send_json({"message": str(exc)}, status_code=400, status="error")

    def get_job(self, job_id: str) -> Job | None:
        with JOBS_LOCK:
            return JOBS.get(job_id)

    def read_json(self) -> dict[str, Any]:
        length = int(self.headers.get("Content-Length", "0"))
        raw = self.rfile.read(length).decode("utf-8")
        if not raw:
            return {}
        data = json.loads(raw)
        if not isinstance(data, dict):
            raise ValueError("Expected a JSON object.")
        return data

    def send_json(self, data: dict[str, Any], status_code: int = 200, status: str = "ok") -> None:
        body = json_bytes(data, status=status)
        self.send_response(status_code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, format: str, *args: Any) -> None:
        print("%s - %s" % (self.address_string(), format % args))


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Run the local imagery web UI.")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8765)
    return parser


def main() -> int:
    args = build_parser().parse_args()
    server = ThreadingHTTPServer((args.host, args.port), ImageryHandler)
    print(f"Imagery workbench running at http://{args.host}:{args.port}")
    print(f"DeepSeek API file: {DEFAULT_API_ENV_FILE}")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        threading.Thread(target=server.shutdown, daemon=True).start()
        server.server_close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
