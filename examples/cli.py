"""터미널 CLI — Team multi-agent 진행 step 별 표시."""
import argparse
import sys
import time

from client.runtime import TeamRuntimeClient


def main():
    p = argparse.ArgumentParser()
    p.add_argument("prompt")
    p.add_argument("--session", default=None)
    args = p.parse_args()

    c = TeamRuntimeClient()
    print(f"▶ team invoke: {args.prompt}\n")
    t0 = time.time()
    workers = {}
    final = ""

    for ev in c.stream_workers(args.prompt, session_id=args.session):
        t = ev["type"]
        if t == "worker_start":
            nid = ev["node_id"]
            workers[nid] = {"started": time.time(), "tokens": 0}
            print(f"  [{ev['agent_name']}] 시작…", file=sys.stderr)
        elif t == "worker_token":
            nid = ev["node_id"]
            if nid in workers:
                workers[nid]["tokens"] += 1
        elif t == "worker_done":
            nid = ev["node_id"]
            if nid in workers:
                elapsed = time.time() - workers[nid]["started"]
                tail = ev["output_tail"][:120].replace("\n", " ")
                print(f"  ✓ ({elapsed:.1f}s · {ev['tokens']}t) {tail}", file=sys.stderr)
        elif t == "team_final":
            final = ev["output"]

    print(f"\n총 {time.time()-t0:.1f}s · workers={len(workers)}")
    print(f"\n=== 최종 결과 ===\n{final}")


if __name__ == "__main__":
    main()
