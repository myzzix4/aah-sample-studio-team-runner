"""각 worker 요약 + 최종 응답 → 이메일 발송 (SES).

위원회 같은 multi-agent 케이스에 적합 — 사람이 이메일로 결과 검토.
"""
import os

import boto3

from client.runtime import TeamRuntimeClient

_ses = boto3.client("ses")


def handler(event, context):
    prompt = event["prompt"]
    to_addr = event.get("to") or os.environ["DEFAULT_TO"]
    from_addr = os.environ["SES_FROM"]

    c = TeamRuntimeClient()
    workers = []
    final = ""
    for ev in c.stream_workers(prompt):
        if ev["type"] == "worker_done":
            workers.append(ev)
        elif ev["type"] == "team_final":
            final = ev["output"]

    body_text = f"Q: {prompt}\n\n=== 각 worker 결과 ===\n"
    for w in workers:
        body_text += f"\n[node:{w['node_id']}] status={w['status']}\n{w['output_tail']}\n"
    body_text += f"\n=== 최종 결과 ===\n{final}"

    _ses.send_email(
        Source=from_addr,
        Destination={"ToAddresses": [to_addr]},
        Message={
            "Subject": {"Data": f"[AAH Team] {prompt[:60]}"},
            "Body": {"Text": {"Data": body_text}},
        },
    )
    return {"sent_to": to_addr, "workers": len(workers)}
