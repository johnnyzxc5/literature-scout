# Security and private configuration

Keep API keys in your private `.env` or environment. Keep Google/NotebookLM sessions outside versioned source. `.gitignore` excludes common credential files, research data and runtime caches. The public-tree check rejects common credential material and personal data paths among tracked files.

Credential values are redacted from tool logs/errors. Do not publish raw provider responses, full environment dumps, session JSON or private receipts. `doctor` only reports presence checks. Custom data directories must be ignored separately or placed outside your checkout.

Use separate configurations and sessions for different users. The CLI defaults to local output. Zotero writes require an explicit operation, and NotebookLM ingestion defaults to preview. The MCP server is intended for local authenticated users; remote hosting needs an authenticated access layer and account isolation.

If credentials were committed to any repository, revoke/rotate them with the provider. Removing them from current files does not remove them from old commits. Do not change the old private repository to public or push its historical branches/tags into this public repository.

Report a vulnerability through [GitHub private vulnerability reporting](https://github.com/johnnyzxc5/literature-scout/security/advisories/new). If unavailable, open an issue requesting a private reporting route without including the exploit details or credentials.
