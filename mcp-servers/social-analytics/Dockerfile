FROM python:3.11-slim

WORKDIR /app

# Install dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy application code
COPY . .

# Expose port for HTTP mode
EXPOSE 8001

# Default to HTTP mode for backward compatibility with existing deployments
# Override MCP_TRANSPORT=stdio for STDIO mode (Claude Desktop)
ENV MCP_TRANSPORT=http

# Entry point script to handle both modes
COPY <<'EOF' /app/entrypoint.sh
#!/bin/bash
if [ "$MCP_TRANSPORT" = "stdio" ]; then
    echo "Starting MCP server in STDIO mode..." >&2
    exec python main.py
else
    echo "Starting MCP server in HTTP mode on port ${MCP_SERVER_PORT:-8001}..." >&2
    exec uvicorn http_server:app --host ${MCP_SERVER_HOST:-0.0.0.0} --port ${MCP_SERVER_PORT:-8001}
fi
EOF

RUN chmod +x /app/entrypoint.sh

CMD ["/app/entrypoint.sh"]
