from dependency_injector import containers, providers

from alpha import (
    ADProvider,
    AuthenticationService,
    DatabaseProvider,
    GroupWithObjects,
    KeyCloakOIDCConnector,
    KeyCloakProvider,
    LDAPConnector,
    LDAPProvider,
    OIDCConnector,
    OIDCProvider,
    Permission,
    RepositoryModel,
    SqlAlchemyDatabase,
    SqlAlchemyRepository,
    SqlAlchemyUnitOfWork,
    SqlRepository,
    StaticConfigProvider,
    UserLifecycleManagement,
    UserWithObjects,
)
from alpha.factories.jwt_factory import JWTFactory

from gatekeeper.mappers.mapper import Mapper


class Container(containers.DeclarativeContainer):
    config = providers.Configuration()

    token_factory = providers.Singleton(
        JWTFactory,
        secret=config.jwt.secret,
        lifetime_seconds=config.jwt.lifetime_seconds.as_int(),
        issuer=config.jwt.issuer,
    )

    database = providers.Singleton(
        SqlAlchemyDatabase,
        conn_str=config.database.url,
        create_schema=False,
        create_tables=True,
        mapper=Mapper,
    )

    repositories = providers.List(
        RepositoryModel(
            name="users",
            repository=SqlAlchemyRepository[UserWithObjects],
            default_model=UserWithObjects,
            interface=SqlRepository,
        ),
        RepositoryModel(
            name="groups",
            repository=SqlAlchemyRepository[GroupWithObjects],
            default_model=GroupWithObjects,
            interface=SqlRepository,
        ),
        RepositoryModel(
            name="permissions",
            repository=SqlAlchemyRepository[Permission],
            default_model=Permission,
            interface=SqlRepository,
        ),
    )

    unit_of_work = providers.Factory(
        SqlAlchemyUnitOfWork,
        db=database,
        repos=repositories,
    )

    static_provider = providers.Factory(
        StaticConfigProvider,
        static_users=config.providers.static.users,
        token_factory=token_factory,
    )

    database_provider = providers.Factory(
        DatabaseProvider,
        uow=unit_of_work,
        token_factory=token_factory,
    )

    ldap_connector = providers.Singleton(
        LDAPConnector,
        server_url=config.providers.ldap.server_url,
        server_port=config.providers.ldap.server_port.as_int(),
        use_tls=config.providers.ldap.use_tls.as_bool(),
        bind_dn=config.providers.ldap.bind_dn,
        bind_password=config.providers.ldap.bind_password,
    )

    ldap_provider = providers.Factory(
        LDAPProvider,
        connector=ldap_connector,
        search_base=config.providers.ldap.search_base,
        search_filter_key=config.providers.ldap.search_filter_key,
        auto_connect=config.providers.ldap.auto_connect.as_bool(),
        token_factory=token_factory,
    )

    ad_connector = providers.Singleton(
        LDAPConnector,
        server_url=config.providers.ad.server_url,
        server_port=config.providers.ad.server_port.as_int(),
        use_tls=config.providers.ad.use_tls.as_bool(),
        bind_dn=config.providers.ad.bind_dn,
        bind_password=config.providers.ad.bind_password,
    )

    ad_provider = providers.Factory(
        ADProvider,
        connector=ad_connector,
        search_base=config.providers.ad.search_base,
        search_filter_key=config.providers.ad.search_filter_key,
        auto_connect=config.providers.ad.auto_connect.as_bool(),
        token_factory=token_factory,
    )

    oidc_connector = providers.Singleton(
        OIDCConnector,
        token_url=config.providers.oidc.token_url,
        userinfo_url=config.providers.oidc.userinfo_url,
        introspection_url=config.providers.oidc.introspection_url,
        client_id=config.providers.oidc.client_id,
        client_secret=config.providers.oidc.client_secret,
        verify_tls=config.providers.oidc.verify_tls.as_bool(),
    )

    oidc_provider = providers.Factory(
        OIDCProvider,
        connector=oidc_connector,
        token_factory=token_factory,
    )

    keycloak_connector = providers.Singleton(
        KeyCloakOIDCConnector,
        base_url=config.providers.keycloak.base_url,
        realm=config.providers.keycloak.realm,
        client_id=config.providers.keycloak.client_id,
        client_secret=config.providers.keycloak.client_secret,
        verify_tls=config.providers.keycloak.verify_tls.as_bool(),
    )

    keycloak_provider = providers.Factory(
        KeyCloakProvider,
        connector=keycloak_connector,
        token_factory=token_factory,
    )

    identity_provider = providers.Selector(
        config.authentication.identity_provider,
        static=static_provider,
        database=database_provider,
        ldap=ldap_provider,
        ad=ad_provider,
        oidc=oidc_provider,
        keycloak=keycloak_provider,
    )

    authentication_service = providers.Factory(
        AuthenticationService,
        identity_provider=identity_provider,
        use_cookies=config.authentication.use_cookies.as_bool(),
        merge_with_database_users=(
            config.authentication.merge_with_database_users.as_bool()
        ),
        merge_with_database_groups=(
            config.authentication.merge_with_database_groups.as_bool()
        ),
        uow=unit_of_work,
        user_model=UserWithObjects,
        group_model=GroupWithObjects,
    )

    user_lifecycle_management = providers.Factory(
        UserLifecycleManagement,
        uow=unit_of_work,
        user_model=UserWithObjects,
        group_model=GroupWithObjects,
        permission_model=Permission,
        password_support=True,
    )
