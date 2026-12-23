# MCP setup

Install `.[mcp]` or `.[all]`. The server supports stdio by default, plus Streamable HTTP and legacy SSE. It uses the supported MCP Python SDK 1.x line; the dependency deliberately includes `<2` because its FastMCP import differs from SDK 2.x. See the [SDK 1.x documentation](https://py.sdk.modelcontextprotocol.io/v1/).

```sh
lit-scout --env-file /private/path/.env mcp
lit-scout --env-file /private/path/.env mcp --transport streamable-http
lit-scout --env-file /private/path/.env mcp --transport sse
```

For a client that starts the server by itself with stdio, the configuration usually looks like this:

```json
{
  "mcpServers": {
    "literature-scout": {
      "command": "/absolute/path/to/.venv/bin/lit-scout",
      "args": ["--env-file", "/absolute/path/to/my/.env", "mcp"]
    }
  }
}
```

On Windows use the absolute `.venv\Scripts\lit-scout.exe` path. Configure per-user paths; the example is not a file to copy unchanged.

HTTP binds to `127.0.0.1:8080` by default. Streamable HTTP uses `/mcp`; legacy SSE uses `/sse` with its companion message endpoint. Choose the transport supported by your client.

| MCP tool | Provider/configuration |
| --- | --- |
| `query_openalex` | OpenAlex; your key |
| `query_semantic_scholar` | Semantic Scholar; optional key |
| `query_arxiv` | arXiv; categories selected by the caller |
| `resolve_doi_publisher_metadata` | Crossref |
| `get_author_profile_and_graph` | OpenAlex; author identities need human verification |
| `resolve_open_access_pdf_url` | Unpaywall; your contact email |
| `list_research_workspaces` | Your local output directory |
| `list_notebooks` | Your optional NotebookLM session |
| `query_notebook` | An explicitly selected NotebookLM notebook |

MCP exposes read-only queries. Agents can run the longer screening pipeline or explicit uploads through the CLI. Provider HTTP requests have timeouts and return structured errors. A model or provider key is not needed to start the server and list its tools.

## Docker

Build from the repository root:

```sh
docker build -f mcp_academic_server/Dockerfile -t literature-scout-mcp .
docker run --rm --env-file .env -p 127.0.0.1:8080:8080 literature-scout-mcp
```

The container runs as an unprivileged user and listens on all interfaces inside the container; the port mapping above exposes it only on the host's loopback interface. Keys are supplied at runtime and `.env` is excluded from the build context. This image installs MCP without the optional NotebookLM client.

The server does not implement user authentication or account isolation for remote HTTP consumers. To deploy beyond your own machine, put it behind an authenticated access layer and configure the SDK's transport security for the actual host/origin. Sharing an endpoint may expose your NotebookLM data or consume your provider quota. A shared service needs per-user credentials/session isolation; use separate installations for independent users. Docker build/run is separate from the offline Python tests.
