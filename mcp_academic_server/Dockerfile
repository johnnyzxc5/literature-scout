FROM python:3.12-slim
WORKDIR /app
COPY pyproject.toml README.md LICENSE ./
COPY tools ./tools
COPY mcp_academic_server ./mcp_academic_server
RUN pip install --no-cache-dir ".[mcp]" && useradd --create-home scout && chown scout:scout /app
USER scout
ENV MCP_HOST=0.0.0.0 MCP_PORT=8080 LITERATURE_SCOUT_DATA_DIR=/app/data
EXPOSE 8080
CMD ["lit-scout", "mcp", "--transport", "streamable-http"]
