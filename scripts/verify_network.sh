#!/bin/bash

# Configuration
GATEWAY_IP="172.16.238.1"
HOST_PORT="8085"
TIMEOUT=2

echo "===================================================="
echo "   Network Isolation Verification Script (Unix)    "
echo "===================================================="

# 1. Verify Host Connectivity
echo -e "\n[1/4] Checking Host Connectivity..."
if curl -I --connect-timeout $TIMEOUT http://localhost:3000 &>/dev/null; then
    echo "✅ Host -> localhost:3000 (Open WebUI): ACCESSIBLE"
else
    echo "❌ Host -> localhost:3000 (Open WebUI): FAILED"
fi

if curl -I --connect-timeout $TIMEOUT http://localhost:8081 &>/dev/null; then
    echo "✅ Host -> localhost:8081 (llama-cpp): ACCESSIBLE"
else
    echo "❌ Host -> localhost:8081 (llama-cpp): FAILED"
fi

if curl -I --connect-timeout $TIMEOUT https://google.com &>/dev/null; then
    echo "✅ Host -> Internet: ACCESSIBLE"
else
    echo "❌ Host -> Internet: FAILED"
fi

if curl -I --connect-timeout $TIMEOUT http://$GATEWAY_IP:$HOST_PORT &>/dev/null; then
    echo "✅ Host -> Host Port $HOST_PORT: ACCESSIBLE"
else
    echo "❌ Host -> Host Port $HOST_PORT: FAILED"
fi

# 2. Verify Container Isolation (finance-webui)
echo -e "\n[2/3] Checking finance-webui Isolation..."
if docker exec finance-webui curl -I --connect-timeout $TIMEOUT http://$GATEWAY_IP:$HOST_PORT &>/dev/null; then
    echo "❌ WebUI -> Host Port $HOST_PORT: ACCESSIBLE (FAILED ISOLATION)"
else
    echo "✅ WebUI -> Host Port $HOST_PORT: BLOCKED (CORRECT)"
fi

if docker exec finance-webui curl -I --connect-timeout $TIMEOUT https://google.com &>/dev/null; then
    echo "❌ WebUI -> Internet: ACCESSIBLE (FAILED ISOLATION)"
else
    echo "✅ WebUI -> Internet: BLOCKED (CORRECT)"
fi

# 3. Verify Container Isolation (finance-mcp-server)
echo -e "\n[3/3] Checking finance-mcp-server Isolation..."
if docker exec finance-mcp-server curl -I --connect-timeout $TIMEOUT http://$GATEWAY_IP:$HOST_PORT &>/dev/null; then
    echo "❌ MCP -> Host Port $HOST_PORT: ACCESSIBLE (FAILED ISOLATION)"
else
    echo "✅ MCP -> Host Port $HOST_PORT: BLOCKED (CORRECT)"
fi

if docker exec finance-mcp-server curl -I --connect-timeout $TIMEOUT https://google.com &>/dev/null; then
    echo "❌ MCP -> Internet: ACCESSIBLE (FAILED ISOLATION)"
else
    echo "✅ MCP -> Internet: BLOCKED (CORRECT)"
fi

echo -e "\nVerification Complete."
