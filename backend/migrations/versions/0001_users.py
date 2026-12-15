from alembic import op
import sqlalchemy as sa
revision="0001_users"
down_revision=None
branch_labels=None
depends_on=None
def upgrade():
    role=sa.Enum("buyer","business","partner","admin",name="user_role")
    role.create(op.get_bind(),checkfirst=True)
    op.create_table("users",
      sa.Column("id",sa.Integer(),primary_key=True),
      sa.Column("email",sa.String(255),nullable=False),
      sa.Column("full_name",sa.String(160),nullable=False),
      sa.Column("password_hash",sa.String(255),nullable=False),
      sa.Column("role",role,nullable=False,server_default="buyer"),
      sa.Column("is_active",sa.Boolean(),nullable=False,server_default=sa.true()),
      sa.Column("created_at",sa.DateTime(timezone=True),nullable=False,server_default=sa.func.now()))
    op.create_index("ix_users_email","users",["email"],unique=True)
def downgrade():
    op.drop_index("ix_users_email",table_name="users")
    op.drop_table("users")
    sa.Enum(name="user_role").drop(op.get_bind(),checkfirst=True)
