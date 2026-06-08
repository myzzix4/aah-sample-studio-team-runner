"""Lambda — Team 호출 시 각 worker 응답을 DynamoDB 로 audit 저장.

요구 인프라:
  - DynamoDB table: TeamAuditLog (PK: session_id, SK: node_id)
  - Lambda env: AGENT_RUNTIME_ARN + AUDIT_TABLE
  - IAM: invoke_agent_runtime + dynamodb:PutItem
"""
import os
import uuid
from datetime import datetime

import boto3

from client.runtime import TeamRuntimeClient

_ddb = boto3.resource("dynamodb")
_table = _ddb.Table(os.environ["AUDIT_TABLE"])


def lambda_handler(event, context):
    prompt = event["prompt"]
    session_id = event.get("session_id") or str(uuid.uuid4())

    c = TeamRuntimeClient()
    workers_seen = {}
    final = ""

    for ev in c.stream_workers(prompt, session_id=session_id):
        if ev["type"] == "worker_done":
            nid = ev["node_id"]
            workers_seen[nid] = ev
            _table.put_item(Item={
                "session_id": session_id, "node_id": str(nid),
                "ts": datetime.utcnow().isoformat() + "Z",
                "status": ev["status"], "output_tail": ev["output_tail"],
                "tokens": ev["tokens"], "agent": "worker",
            })
        elif ev["type"] == "team_final":
            final = ev["output"]

    _table.put_item(Item={
        "session_id": session_id, "node_id": "_final",
        "ts": datetime.utcnow().isoformat() + "Z",
        "prompt": prompt, "final": final, "workers_count": len(workers_seen),
    })
    return {"session_id": session_id, "workers": len(workers_seen),
              "final_chars": len(final)}
