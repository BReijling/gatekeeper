import ast
import json
import logging

from gatekeeper.post_process import main, redact_request_logs


def test_generated_request_debug_logs_redact_credential_values(caplog):
    source = '''
import json
import logging

@inject
def update_password(update_credentials):
    if logging_level_checker("debug"):
        payload = json.dumps(
            dict(update_credentials=update_credentials.to_dict()),
            cls=JSONEncoder
        )
        logging.debug(f"using these parameters: {payload}")
'''
    redacted_source = redact_request_logs(source)
    namespace = {
        "JSONEncoder": json.JSONEncoder,
        "logging_level_checker": lambda level: True,
        "inject": lambda function: function,
    }

    exec(redacted_source, namespace)
    caplog.set_level(logging.DEBUG)

    class Credentials:
        def to_dict(self):
            return {
                "username": "alice",
                "password": "current-value",
                "new_password": "next-value",
            }

    namespace["update_password"](Credentials())

    assert "current-value" not in caplog.text
    assert "next-value" not in caplog.text
    assert "***" in caplog.text


def test_post_process_updates_generated_controller_files(tmp_path, monkeypatch):
    controller = tmp_path / "api" / "gatekeeper_api" / "controllers"
    controller.mkdir(parents=True)
    generated_file = controller / "auth_controller.py"
    generated_file.write_text(
        'import json\n'
        '@inject\n'
        'def login(credentials):\n'
        '    payload = json.dumps(dict(credentials=credentials.to_dict()))\n',
        encoding="utf-8",
    )
    monkeypatch.chdir(tmp_path)

    main()

    generated_source = generated_file.read_text(encoding="utf-8")
    assert "_redact_sensitive_values(dict(" in generated_source
    assert redact_request_logs(generated_source) == generated_source
    tree = ast.parse(generated_source)
    login = next(
        node
        for node in tree.body
        if isinstance(node, ast.FunctionDef) and node.name == "login"
    )
    assert len(login.decorator_list) == 1
    assert isinstance(login.decorator_list[0], ast.Name)
    assert login.decorator_list[0].id == "inject"
