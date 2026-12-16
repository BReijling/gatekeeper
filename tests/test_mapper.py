import sqlalchemy as sa

from alpha import GroupWithObjects, Permission, SqlMapper, UserWithObjects

from gatekeeper.mappers.mapper import Mapper


def test_mapper_imperatively_maps_models_and_relationships():
    Mapper.start_mapping()

    assert isinstance(Mapper, SqlMapper)
    assert sa.inspect(UserWithObjects)
    assert sa.inspect(GroupWithObjects)
    assert sa.inspect(Permission)
    assert {"users", "groups", "permissions"} <= set(Mapper.metadata.tables)

    database = sa.create_engine("sqlite:///:memory:")
    Mapper.metadata.create_all(database)
    with sa.orm.Session(database) as session:
        permission = Permission(name="users:read")
        group = GroupWithObjects(
            name="readers", permissions=[permission]
        )
        user = UserWithObjects(
            username="alice",
            groups=[group],
            permissions=[permission],
        )
        session.add(user)
        session.commit()

        loaded_user = session.scalar(
            sa.select(UserWithObjects).where(
                UserWithObjects.username == "alice"
            )
        )

        assert loaded_user is not None
        assert loaded_user.groups[0].name == "readers"
        assert loaded_user.permissions[0].name == "users:read"
