# Sample #6 — Studio Team Runner (Multi-Agent Client)

| 차원 | 선택 |
|---|---|
| **UI** | ❌ 없음 |
| **Agent** | ✅ AAH Agent Team Studio 산출물 (multi-agent ARN, 외부에서 호출) |

Studio 에서 만든 **multi-agent Team** 의 baked ARN을 외부 시스템에서 호출하는 client.

#5 와 코드 패턴은 비슷하지만, Team 응답에는 **여러 specialist 의 중간 결과** 가 함께 포함됨 — SSE 이벤트로 각 worker 의 진행 상황을 시각화/로깅.

## 디렉토리

- `client/runtime.py` — `TeamRuntimeClient` (boto3 + SSE step 분류)
- `examples/`
  - `cli.py` — 터미널에서 multi-agent 진행 step 별로 표시
  - `audit_to_dynamo.py` — Lambda + DynamoDB 로 각 worker 응답 별도 row 저장 (감사/분석용)
  - `summary_to_email.py` — Team 응답 + 각 worker 요약 → 이메일 발송 (SES)

## 빠른 시작

\`\`\`bash
export AGENT_RUNTIME_ARN="arn:aws:bedrock-agentcore:..."
pip install boto3
python examples/cli.py "보험금 청구 심사해줘 (정상 케이스: 30대, 입원 5일)"
\`\`\`

출력 예:

\`\`\`
▶ team invoke
  [worker:법률 검토] (8.3s) 약관상 지급 가능
  [worker:손해사정] (12.1s) 청구 금액 적정
  [worker:컴플라이언스] (5.7s) 추가 검토 불필요
  [supervisor:위원장 평결] 지급 결정 — 신속 처리 권고

총 26.1s · workers=3 · final tokens=812
\`\`\`

## 매니페스트 없음

#5 와 마찬가지로 **배포 대상이 아닌 레시피 repo**. Code Deploy 의 샘플 #6 카드 클릭 시 `/teams` 페이지로 이동.
