Invoke-RestMethod -Uri "http://localhost:8080/invocations" -Method Post -ContentType "application/json" -Body '{"prompt":"get pod list"}' |  ConvertTo-Json -Depth 10

Invoke-RestMethod -Method POST -Uri "http://localhost:8101/mcp/" -ContentType "application/json" -Headers @{Accept="application/json, text/event-stream"} -Body '{"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2024-11-05","capabilities":{},"clientInfo":{"name":"powershell","version":"1.0"}}}'

{
  "jsonrpc":"2.0",
  "id":1,
  "method":"tools/list"
}

{
  "jsonrpc": "2.0",
  "id": 2,
  "method": "tools/call",
  "params": {
    "name": "k8s_read_list_pods",
    "arguments": {
      "namespace": "local"
    }
  }
}

$REGION="us-east-1"
$RUNTIME_ARN="arn:aws:bedrock-agentcore:us-east-1:325137989584:runtime/k8s_read-PIj2jX9Kv1"

$ENCODED_ARN = [System.Uri]::EscapeDataString($RUNTIME_ARN)

$AGENT_CARD_URL = "https://bedrock-agentcore.$REGION.amazonaws.com/runtimes/$ENCODED_ARN/invocations/.well-known/agent-card.json"

$AGENT_CARD_URL

https://bedrock-agentcore.us-east-1.amazonaws.com/runtimes/arn%3Aaws%3Abedrock-agentcore%3Aus-east-1%3A325137989584%3Aruntime%2Fk8s_read-PIj2jX9Kv1/invocations/.well-known/agent-card.json