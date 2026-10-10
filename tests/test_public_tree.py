import secrets

from scripts.check_public_tree import scan


def test_scan_detects_private_file_and_literal_without_disclosing_value(tmp_path):
    credential = secrets.token_hex(20)
    path = tmp_path / "unsafe.py"
    path.write_text('EXAMPLE_API_KEY = "' + credential + '"\n')
    account = tmp_path / "service_account.json"
    account.write_text("{}")
    findings = scan(tmp_path, [path, account])
    assert {finding["rule"] for finding in findings} == {"credential_literal", "private_file"}
    assert credential not in str(findings)


def test_scan_accepts_empty_env_template(tmp_path):
    path = tmp_path / ".env.example"
    path.write_text("OPENALEX_API_KEY=\nZOTERO_API_KEY=\n")
    assert not scan(tmp_path, [path])
