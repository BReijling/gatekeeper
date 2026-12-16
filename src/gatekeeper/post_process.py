import ast
from pathlib import Path


_REDACTION_HELPER = '''
def _redact_sensitive_values(value):
    sensitive_fields = {
        "password",
        "new_password",
        "client_secret",
        "secret",
        "token",
        "access_token",
        "refresh_token",
        "api_key",
    }
    if isinstance(value, dict):
        return {
            key: (
                "***"
                if str(key).lower() in sensitive_fields
                else _redact_sensitive_values(item)
            )
            for key, item in value.items()
        }
    if isinstance(value, list):
        return [_redact_sensitive_values(item) for item in value]
    return value

'''


def _line_offset(source: str, line_number: int) -> int:
    return sum(
        len(line)
        for line in source.splitlines(keepends=True)[: line_number - 1]
    )


def redact_request_logs(source: str) -> str:
    tree = ast.parse(source)
    replacements: list[tuple[int, int, str]] = []
    lines = source.splitlines(keepends=True)

    for node in ast.walk(tree):
        if not isinstance(node, ast.Assign):
            continue
        if not any(
            isinstance(target, ast.Name) and target.id == "payload"
            for target in node.targets
        ):
            continue

        call = node.value
        if not isinstance(call, ast.Call) or not isinstance(
            call.func, ast.Attribute
        ):
            continue
        if (
            not isinstance(call.func.value, ast.Name)
            or call.func.value.id != "json"
            or call.func.attr != "dumps"
            or not call.args
        ):
            continue

        argument = call.args[0]
        if not isinstance(argument, ast.Call) or not isinstance(
            argument.func, ast.Name
        ):
            continue
        if argument.func.id != "dict":
            continue

        start = _line_offset(source, argument.lineno)
        end = _line_offset(source, argument.end_lineno)
        start += len(
            lines[argument.lineno - 1]
            .encode("utf-8")[: argument.col_offset]
            .decode("utf-8")
        )
        end += len(
            lines[argument.end_lineno - 1]
            .encode("utf-8")[: argument.end_col_offset]
            .decode("utf-8")
        )
        replacements.append((start, end, source[start:end]))

    if not replacements:
        return source

    for start, end, expression in reversed(replacements):
        source = (
            source[:start]
            + f"_redact_sensitive_values({expression})"
            + source[end:]
        )

    tree = ast.parse(source)
    first_function = next(
        node
        for node in tree.body
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))
    )
    insertion_line = min(
        (decorator.lineno for decorator in first_function.decorator_list),
        default=first_function.lineno,
    )
    insert_at = _line_offset(source, insertion_line)
    source = source[:insert_at] + _REDACTION_HELPER + source[insert_at:]
    ast.parse(source)
    return source


def main() -> None:
    for controller in Path("api").rglob("controllers/*.py"):
        source = controller.read_text(encoding="utf-8")
        redacted_source = redact_request_logs(source)
        if redacted_source != source:
            controller.write_text(redacted_source, encoding="utf-8")
