import pytest

from alpha import (
    ADProvider,
    DatabaseProvider,
    KeyCloakProvider,
    LDAPProvider,
    OIDCProvider,
    StaticConfigProvider,
    UserWithObjects,
)

from gatekeeper import init_container
from gatekeeper.containers.container import Container


def test_init_container_reads_provider_selection_from_yaml(tmp_path):
    config_path = tmp_path / "config.yaml"
    config_path.write_text(
        "authentication:\n  identity_provider: oidc\n",
        encoding="utf-8",
    )

    container = init_container(config_path)

    assert container.config.authentication.identity_provider() == "oidc"


@pytest.fixture
def container():
    result = Container()
    result.config.from_dict(
        {
            "authentication": {
                "identity_provider": "static",
                "use_cookies": False,
                "merge_with_database_users": False,
                "merge_with_database_groups": False,
            },
            "jwt": {
                "secret": "a-test-secret-that-is-long-enough-123",
                "lifetime_seconds": 900,
                "issuer": "https://test.example",
            },
            "database": {"url": "sqlite:///:memory:"},
            "providers": {
                "static": {"users": []},
                "ldap": {
                    "server_url": "localhost",
                    "server_port": 636,
                    "use_tls": False,
                    "bind_dn": "",
                    "bind_password": "",
                    "search_base": "ou=users,dc=example,dc=test",
                    "search_filter_key": "uid",
                    "auto_connect": False,
                },
                "ad": {
                    "server_url": "localhost",
                    "server_port": 636,
                    "use_tls": False,
                    "bind_dn": "",
                    "bind_password": "",
                    "search_base": "CN=users,DC=example,DC=test",
                    "search_filter_key": "sAMAccountName",
                    "auto_connect": False,
                },
                "oidc": {
                    "token_url": "https://identity.example/token",
                    "userinfo_url": None,
                    "introspection_url": None,
                    "client_id": "test-client",
                    "client_secret": "test-client-secret",
                    "verify_tls": True,
                },
                "keycloak": {
                    "base_url": "https://identity.example",
                    "realm": "test",
                    "client_id": "test-client",
                    "client_secret": "test-client-secret",
                    "verify_tls": True,
                },
            },
        }
    )
    return result


@pytest.mark.parametrize(
    ("name", "expected"),
    [
        ("static", StaticConfigProvider),
        ("database", DatabaseProvider),
        ("ldap", LDAPProvider),
        ("ad", ADProvider),
        ("oidc", OIDCProvider),
        ("keycloak", KeyCloakProvider),
    ],
)
def test_identity_provider_is_selected_from_configuration(
    container, name, expected
):
    container.config.from_dict(
        {"authentication": {"identity_provider": name}}
    )

    service = container.authentication_service()

    assert isinstance(service._identity_provider, expected)


def test_unit_of_work_uses_database_and_repositories(container):
    container.config.from_dict(
        {"authentication": {"identity_provider": "database"}}
    )

    service = container.user_lifecycle_management()
    new_user = UserWithObjects(username="alice")
    new_user.password = "example" + "-password"
    user = service.add_user(new_user)

    assert service.get_user(str(user.id)).username == "alice"

    with container.unit_of_work() as unit_of_work:
        assert hasattr(unit_of_work, "users")
        assert hasattr(unit_of_work, "groups")
        assert hasattr(unit_of_work, "permissions")
