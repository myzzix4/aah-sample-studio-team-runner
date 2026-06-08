"""Studio Team multi-agent runtime client.

#5 의 AgentRuntimeClient 와 비슷하지만 SSE 이벤트에서 worker step 별 분류 추가.
컨테이너 안의 multi-agent workflow 진행을 SSE 로 받음:
  - step_begin {node_id, agent_name}
  - token {text}        # per-worker streaming
  - tool_use_start {name}
  - step {node_id, status, output_tail}
  - done {final}
"""
import json
import os
import time
from typing import Iterator, Optional

import boto3


class TeamRuntimeClient:
    def __init__(self, runtime_arn: Optional[str] = None, region: str = "us-east-1"):
        self.runtime_arn = runtime_arn or os.environ["AGENT_RUNTIME_ARN"]
        self.region = region
        self._client = boto3.client("bedrock-agentcore", region_name=region)

    def invoke(self, prompt: str, session_id: Optional[str] = None) -> dict:
        """Buffered — 전체 응답 한방."""
        payload = json.dumps({"input": prompt, "session_id": session_id or "default"},
                              ensure_ascii=False).encode("utf-8")
        r = self._client.invoke_agent_runtime(
            agentRuntimeArn=self.runtime_arn, payload=payload,
            contentType="application/json", accept="application/json",
            runtimeSessionId=session_id or "default",
        )
        try: return json.loads(r["response"].read().decode("utf-8"))
        except Exception: return {"output": "(parse error)"}

    def stream_workers(self, prompt: str, session_id: Optional[str] = None) -> Iterator[dict]:
        """SSE — worker step 별로 type 분류한 이벤트 emit.

        yields:
          {"type":"worker_start", "node_id":..., "agent_name":...}
          {"type":"worker_token", "node_id":..., "text":...}
          {"type":"worker_done",  "node_id":..., "status":..., "output_tail":..., "tokens":...}
          {"type":"team_final",   "output":...}
        """
        payload = json.dumps({"input": prompt, "session_id": session_id or "default"},
                              ensure_ascii=False).encode("utf-8")
        r = self._client.invoke_agent_runtime(
            agentRuntimeArn=self.runtime_arn, payload=payload,
            contentType="application/json", accept="text/event-stream",
            runtimeSessionId=session_id or "default",
        )
        buf = b""
        for chunk in iter(lambda: r["response"].read(2048), b""):
            buf += chunk
            while b"\n\n" in buf:
                blk, buf = buf.split(b"\n\n", 1)
                lines = blk.decode().split("\n")
                ev = next((l[6:].strip() for l in lines if l.startswith("event:")), "")
                data = "\n".join(l[5:].strip() for l in lines if l.startswith("data:"))
                if not data: continue
                try: d = json.loads(data)
                except Exception: continue

                if ev == "step_begin":
                    yield {"type": "worker_start",
                              "node_id": d.get("node_id") or d.get("step"),
                              "agent_name": d.get("node_type") or d.get("name", "")}
                elif ev == "token":
                    yield {"type": "worker_token",
                              "node_id": d.get("node_id") or d.get("step"),
                              "text": d.get("text", "")}
                elif ev in ("step", "trace"):
                    yield {"type": "worker_done",
                              "node_id": d.get("node_id") or d.get("step"),
                              "status": d.get("status", ""),
                              "output_tail": (d.get("output") or "")[-200:],
                              "tokens": d.get("tokens_out", 0)}
                elif ev == "done":
                    yield {"type": "team_final",
                              "output": d.get("final") or d.get("output", "")}
