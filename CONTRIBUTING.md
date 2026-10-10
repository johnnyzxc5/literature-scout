# Contributing

Use Python 3.10+ and install `python -m pip install -e ".[all,dev]"` inside a virtual environment. Work on a branch and submit a pull request describing the behavior changed and how you checked it.

Before submitting:

```sh
python -m compileall -q tools mcp_academic_server scripts
ruff check .
pytest
python scripts/check_public_tree.py
python -m build
```

Keep stdout machine-readable and progress on stderr. Preserve cross-platform paths, explicit cloud-write flags, bounded API/inference requests, and per-user configuration. Use synthetic fixtures and mocked clients for tests. Do not require real keys or modify cloud libraries in CI.

Changes to provider payload handling need null/missing-field coverage. Changes to uploads need partial-failure and retry coverage. Explain model limitations instead of presenting generated assessments as verified scientific conclusions. Do not commit `.env`, cookies, notebooks, research output or third-party datasets.
