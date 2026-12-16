from uuid import UUID, uuid4

import sqlalchemy as sa
from sqlalchemy.orm import registry, relationship
from sqlalchemy.types import TypeDecorator

from alpha import GroupWithObjects, Permission, SqlMapper, UserWithObjects


class _UUIDString(TypeDecorator[str]):
    impl = sa.String(36)
    cache_ok = True

    def process_bind_param(
        self, value: UUID | str | int | None, dialect: sa.Dialect
    ) -> str | None:
        return str(value) if value is not None else None


class Mapper(SqlMapper):
    convention = {
        "ix": "ix_%(column_0_label)s",
        "uq": "uq_%(table_name)s_%(column_0_name)s",
        "ck": "ck_%(table_name)s_%(constraint_name)s",
        "fk": "fk_%(table_name)s_%(column_0_name)s_%(referred_table_name)s",
        "pk": "pk_%(table_name)s",
    }
    mapper_registry = registry()
    metadata = sa.MetaData(naming_convention=convention)
    started = False
    schema_name = "public"

    users = sa.Table(
        "users",
        metadata,
        sa.Column(
            "id",
            _UUIDString(),
            primary_key=True,
            default=lambda: str(uuid4()),
        ),
        sa.Column("username", sa.String(255), nullable=False, unique=True),
        sa.Column("password", sa.String(255)),
        sa.Column("role", sa.String(100)),
        sa.Column("email", sa.String(255)),
        sa.Column("phone", sa.String(50)),
        sa.Column("display_name", sa.String(255)),
        sa.Column("is_active", sa.Boolean(), nullable=False, default=True),
        sa.Column("admin", sa.Boolean(), nullable=False, default=False),
        sa.Column("last_login", sa.DateTime(timezone=True)),
        sa.Column("created_by", sa.String(255)),
        sa.Column("created_at", sa.DateTime(timezone=True)),
        sa.Column("modified_by", sa.String(255)),
        sa.Column("modified_at", sa.DateTime(timezone=True)),
    )

    groups = sa.Table(
        "groups",
        metadata,
        sa.Column(
            "id",
            _UUIDString(),
            primary_key=True,
            default=lambda: str(uuid4()),
        ),
        sa.Column("name", sa.String(255), nullable=False, unique=True),
        sa.Column("description", sa.Text()),
        sa.Column("is_active", sa.Boolean(), nullable=False, default=True),
        sa.Column("created_by", sa.String(255)),
        sa.Column("created_at", sa.DateTime(timezone=True)),
        sa.Column("modified_by", sa.String(255)),
        sa.Column("modified_at", sa.DateTime(timezone=True)),
    )

    permissions = sa.Table(
        "permissions",
        metadata,
        sa.Column(
            "id",
            _UUIDString(),
            primary_key=True,
            default=lambda: str(uuid4()),
        ),
        sa.Column("name", sa.String(255), nullable=False, unique=True),
        sa.Column("description", sa.Text(), nullable=False, default=""),
        sa.Column("created_by", sa.String(255)),
        sa.Column("created_at", sa.DateTime(timezone=True)),
        sa.Column("modified_by", sa.String(255)),
        sa.Column("modified_at", sa.DateTime(timezone=True)),
    )

    user_groups = sa.Table(
        "user_groups",
        metadata,
        sa.Column(
            "user_id",
            _UUIDString(),
            sa.ForeignKey("users.id", ondelete="CASCADE"),
            primary_key=True,
        ),
        sa.Column(
            "group_id",
            _UUIDString(),
            sa.ForeignKey("groups.id", ondelete="CASCADE"),
            primary_key=True,
        ),
    )

    user_permissions = sa.Table(
        "user_permissions",
        metadata,
        sa.Column(
            "user_id",
            _UUIDString(),
            sa.ForeignKey("users.id", ondelete="CASCADE"),
            primary_key=True,
        ),
        sa.Column(
            "permission_id",
            _UUIDString(),
            sa.ForeignKey("permissions.id", ondelete="CASCADE"),
            primary_key=True,
        ),
    )

    group_permissions = sa.Table(
        "group_permissions",
        metadata,
        sa.Column(
            "group_id",
            _UUIDString(),
            sa.ForeignKey("groups.id", ondelete="CASCADE"),
            primary_key=True,
        ),
        sa.Column(
            "permission_id",
            _UUIDString(),
            sa.ForeignKey("permissions.id", ondelete="CASCADE"),
            primary_key=True,
        ),
    )

    @classmethod
    def start_mapping(cls) -> None:
        if cls.started:
            return

        cls.mapper_registry.map_imperatively(Permission, cls.permissions)
        cls.mapper_registry.map_imperatively(
            GroupWithObjects,
            cls.groups,
            properties={
                "permissions": relationship(
                    Permission,
                    secondary=cls.group_permissions,
                    lazy="selectin",
                )
            },
        )
        cls.mapper_registry.map_imperatively(
            UserWithObjects,
            cls.users,
            properties={
                "groups": relationship(
                    GroupWithObjects,
                    secondary=cls.user_groups,
                    lazy="selectin",
                ),
                "permissions": relationship(
                    Permission,
                    secondary=cls.user_permissions,
                    lazy="selectin",
                ),
            },
        )
        cls.started = True
