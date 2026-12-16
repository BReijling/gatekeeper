# Gatekeeper

Authentication and authorization service built with
[alpha-python](https://alpha-python.readthedocs.io/en/latest/).

## Setup

Gatekeeper is managed with `uv`. Install the project and its dependencies with:

```shell
uv sync
cp config.example.yaml config.yaml
```

Set a private JWT signing secret in `config.yaml` before running the service.
The `authentication.identity_provider` setting selects `static`, `database`,
`ldap`, `ad`, `oidc`, or `keycloak`. Provider and database settings are read
from that same YAML file.

The dependency-injection container and OpenAPI specification are available at
`gatekeeper.containers.container.Container` and
`specification/openapi.yaml`. Install the generator extra and generate the API
with:

```shell
uv sync --extra api-generator
uv run alpha api gen --no-watch
```

The generator runs `post_process.py` to redact credential fields from generated
debug request logs.
