from pathlib import Path

import yaml


def test_password_update_uses_request_body_not_query_parameters():
    specification = yaml.safe_load(
        Path("specification/openapi.yaml").read_text(encoding="utf-8")
    )
    operation = specification["paths"]["/auth/password"]["patch"]
    body_schema = operation["requestBody"]["content"]["application/json"][
        "schema"
    ]

    assert "parameters" not in operation
    assert body_schema == {
        "$ref": "#/components/schemas/PasswordCredentialsUpdate"
    }
    assert operation["x-alpha-service-method"] == "update_password"
