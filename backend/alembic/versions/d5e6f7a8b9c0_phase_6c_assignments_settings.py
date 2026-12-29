"""Add occurrence teacher assignments, gym settings, and branding.

Revision ID: d5e6f7a8b9c0
Revises: c4d5e6f7a8b9
"""

from alembic import op
import sqlalchemy as sa


revision = "d5e6f7a8b9c0"
down_revision = "c4d5e6f7a8b9"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "class_instance_teachers",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("class_instance_id", sa.Integer(), nullable=False),
        sa.Column("teacher_uuid", sa.String(), nullable=False),
        sa.Column("assignment_role", sa.String(), nullable=False, server_default="primary"),
        sa.Column("priority", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("is_current", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("created_by", sa.String(), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=True),
        sa.Column("updated_at", sa.DateTime(), nullable=True),
        sa.ForeignKeyConstraint(["class_instance_id"], ["class_instances.id"]),
        sa.ForeignKeyConstraint(["teacher_uuid"], ["users.user_uuid"]),
        sa.ForeignKeyConstraint(["created_by"], ["users.user_uuid"]),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_class_instance_teachers_id", "class_instance_teachers", ["id"], unique=False)
    op.create_index(
        "ix_class_instance_teachers_class_instance_id",
        "class_instance_teachers",
        ["class_instance_id"],
        unique=False,
    )
    op.create_index(
        "ix_class_instance_teachers_instance_role",
        "class_instance_teachers",
        ["class_instance_id", "assignment_role"],
        unique=False,
    )
    op.create_index(
        "ix_class_instance_teachers_teacher_uuid",
        "class_instance_teachers",
        ["teacher_uuid"],
        unique=False,
    )
    op.create_index("ix_class_instance_teachers_is_current", "class_instance_teachers", ["is_current"], unique=False)
    op.create_index(
        "uq_class_instance_teachers_active_primary",
        "class_instance_teachers",
        ["class_instance_id"],
        unique=True,
        postgresql_where=sa.text("is_current = true AND assignment_role = 'primary'"),
        sqlite_where=sa.text("is_current = 1 AND assignment_role = 'primary'"),
    )

    op.execute(
        """
        INSERT INTO class_instance_teachers
            (class_instance_id, teacher_uuid, assignment_role, priority, is_current)
        SELECT id, teacher_uuid, 'primary', 0, TRUE
        FROM class_instances
        WHERE teacher_uuid IS NOT NULL
        """
    )

    op.create_table(
        "gym_settings",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("gym_id", sa.Integer(), nullable=False),
        sa.Column("teacher_dashboard_visibility", sa.String(), nullable=False, server_default="all_gym_teachers"),
        sa.Column("created_at", sa.DateTime(), nullable=True),
        sa.Column("updated_at", sa.DateTime(), nullable=True),
        sa.ForeignKeyConstraint(["gym_id"], ["gym_locations.id"]),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("gym_id"),
    )
    op.create_index("ix_gym_settings_id", "gym_settings", ["id"], unique=False)
    op.create_index("ix_gym_settings_gym_id", "gym_settings", ["gym_id"], unique=False)
    op.execute(
        """
        INSERT INTO gym_settings (gym_id, teacher_dashboard_visibility)
        SELECT id, 'all_gym_teachers' FROM gym_locations
        """
    )

    op.create_table(
        "gym_brandings",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("gym_id", sa.Integer(), nullable=False),
        sa.Column("primary_color", sa.String(), nullable=False, server_default="#111827"),
        sa.Column("secondary_color", sa.String(), nullable=False, server_default="#374151"),
        sa.Column("accent_color", sa.String(), nullable=False, server_default="#f59e0b"),
        sa.Column("background_color", sa.String(), nullable=False, server_default="#f8fafc"),
        sa.Column("foreground_color", sa.String(), nullable=False, server_default="#111827"),
        sa.Column("logo_asset_url", sa.String(), nullable=True),
        sa.Column("enabled", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("created_at", sa.DateTime(), nullable=True),
        sa.Column("updated_at", sa.DateTime(), nullable=True),
        sa.ForeignKeyConstraint(["gym_id"], ["gym_locations.id"]),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("gym_id"),
    )
    op.create_index("ix_gym_brandings_id", "gym_brandings", ["id"], unique=False)
    op.create_index("ix_gym_brandings_gym_id", "gym_brandings", ["gym_id"], unique=False)

    with op.batch_alter_table("class_feedback", recreate="always") as batch_op:
        batch_op.add_column(sa.Column("primary_teacher_uuid", sa.String(), nullable=True))
        batch_op.create_foreign_key(
            "fk_class_feedback_primary_teacher_uuid",
            "users",
            ["primary_teacher_uuid"],
            ["user_uuid"],
        )
    op.create_index("ix_class_feedback_primary_teacher_uuid", "class_feedback", ["primary_teacher_uuid"], unique=False)
    op.execute(
        """
        UPDATE class_feedback
        SET primary_teacher_uuid = (
            SELECT COALESCE(a.teacher_uuid, ci.teacher_uuid)
            FROM attendance a
            LEFT JOIN class_instances ci ON ci.id = class_feedback.class_instance_id
            WHERE a.id = class_feedback.attendance_id
        )
        WHERE primary_teacher_uuid IS NULL
        """
    )


def downgrade() -> None:
    op.drop_index("ix_class_feedback_primary_teacher_uuid", table_name="class_feedback")
    with op.batch_alter_table("class_feedback", recreate="always") as batch_op:
        batch_op.drop_constraint("fk_class_feedback_primary_teacher_uuid", type_="foreignkey")
        batch_op.drop_column("primary_teacher_uuid")
    op.drop_table("gym_brandings")
    op.drop_table("gym_settings")
    op.drop_table("class_instance_teachers")
