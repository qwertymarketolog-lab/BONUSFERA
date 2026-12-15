from alembic import op
import sqlalchemy as sa

revision = "0002_catalog_puzzles"
down_revision = "0001_users"
branch_labels = None
depends_on = None

def upgrade():
    op.create_table("categories",
        sa.Column("id",sa.Integer(),primary_key=True),
        sa.Column("slug",sa.String(80),nullable=False),
        sa.Column("name",sa.String(120),nullable=False),
        sa.Column("icon",sa.String(16),nullable=False,server_default="🏷️"))
    op.create_index("ix_categories_slug","categories",["slug"],unique=True)
    op.create_table("businesses",
        sa.Column("id",sa.Integer(),primary_key=True),
        sa.Column("slug",sa.String(100),nullable=False),
        sa.Column("name",sa.String(180),nullable=False),
        sa.Column("description",sa.Text(),nullable=False,server_default=""),
        sa.Column("category_id",sa.Integer(),sa.ForeignKey("categories.id"),nullable=False),
        sa.Column("owner_user_id",sa.Integer(),sa.ForeignKey("users.id"),nullable=False),
        sa.Column("demo_notice",sa.String(240),nullable=False,server_default="Демонстрационный пример; партнёрство и интеграция не заявляются."),
        sa.Column("is_published",sa.Boolean(),nullable=False,server_default=sa.true()))
    op.create_index("ix_businesses_slug","businesses",["slug"],unique=True)
    op.create_table("store_locations",
        sa.Column("id",sa.Integer(),primary_key=True),
        sa.Column("business_id",sa.Integer(),sa.ForeignKey("businesses.id"),nullable=False),
        sa.Column("name",sa.String(180),nullable=False),
        sa.Column("city",sa.String(100),nullable=False,server_default="Демо-город"),
        sa.Column("address",sa.String(240),nullable=False,server_default="Тестовый адрес"),
        sa.Column("is_demo",sa.Boolean(),nullable=False,server_default=sa.true()))
    op.create_table("offers",
        sa.Column("id",sa.Integer(),primary_key=True),
        sa.Column("business_id",sa.Integer(),sa.ForeignKey("businesses.id"),nullable=False),
        sa.Column("title",sa.String(180),nullable=False),
        sa.Column("description",sa.Text(),nullable=False),
        sa.Column("reward_type",sa.String(20),nullable=False,server_default="points"),
        sa.Column("reward_value",sa.Integer(),nullable=False,server_default="0"),
        sa.Column("is_published",sa.Boolean(),nullable=False,server_default=sa.true()),
        sa.Column("demo_only",sa.Boolean(),nullable=False,server_default=sa.true()))
    op.create_table("puzzle_campaigns",
        sa.Column("id",sa.Integer(),primary_key=True),
        sa.Column("slug",sa.String(100),nullable=False,unique=True),
        sa.Column("title",sa.String(180),nullable=False),
        sa.Column("description",sa.Text(),nullable=False),
        sa.Column("reward_type",sa.String(20),nullable=False,server_default="points"),
        sa.Column("reward_value",sa.Integer(),nullable=False,server_default="100"),
        sa.Column("required_businesses",sa.Text(),nullable=False,server_default="[]"),
        sa.Column("is_active",sa.Boolean(),nullable=False,server_default=sa.true()),
        sa.Column("demo_only",sa.Boolean(),nullable=False,server_default=sa.true()))

def downgrade():
    op.drop_table("puzzle_campaigns")
    op.drop_table("offers")
    op.drop_table("store_locations")
    op.drop_index("ix_businesses_slug",table_name="businesses")
    op.drop_table("businesses")
    op.drop_index("ix_categories_slug",table_name="categories")
    op.drop_table("categories")
