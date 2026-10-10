# Third-party software, services and data

MIT applies to Literature Scout's source and documentation. It does not relicense external models, provider services, publications, data or dependencies. Dependencies are installed from their upstream distributions and retain their license files.

External providers include OpenAlex, Semantic Scholar, arXiv, Crossref, Unpaywall, Zotero and optional NotebookLM. Consult their API documentation, quotas and terms before using them. Retrieved metadata and source content retain their applicable rights.

Ollama runs a user-selected model. Its model weights and license are separate from this repository. No model weights, SCImago CSV exports, publication PDFs, personal notebook collections or copied API manuals are bundled.

NotebookLM integration uses the independent [notebooklm-py](https://github.com/teng-lin/notebooklm-py) project and is not an official Google API integration. MCP uses the [official Python SDK](https://github.com/modelcontextprotocol/python-sdk/tree/v1.x). Other runtime dependencies are Requests, python-dotenv, the Ollama Python client and PyZotero.
