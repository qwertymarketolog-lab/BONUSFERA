from alembic import op
import sqlalchemy as sa

revision = "0003_puzzle_progress"
down_revision = "0002_catalog_puzzles"
branch_labels = None
depends_on = None

def upgrade():
    op.create_table(
        "puzzle_progress",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("campaign_id", sa.Integer(), sa.ForeignKey("puzzle_campaigns.id"), nullable=False),
        sa.Column("business_slug", sa.String(100), nullable=False),
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.UniqueConstraint("user_id", "campaign_id", "business_slug", name="uq_puzzle_progress_user_campaign_stage"),
    )
    op.create_index("ix_puzzle_progress_user_id", "puzzle_progress", ["user_id"])
    op.create_index("ix_puzzle_progress_campaign_id", "puzzle_progress", ["campaign_id"])
    op.create_table(
        "puzzle_reward_grants",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("campaign_id", sa.Integer(), sa.ForeignKey("puzzle_campaigns.id"), nullable=False),
        sa.Column("reward_type", sa.String(20), nullable=False, server_default="points"),
        sa.Column("reward_value", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("granted_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("demo_only", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.UniqueConstraint("user_id", "campaign_id", name="uq_puzzle_reward_user_campaign"),
    )
    op.create_index("ix_puzzle_reward_grants_user_id", "puzzle_reward_grants", ["user_id"])
    op.create_index("ix_puzzle_reward_grants_campaign_id", "puzzle_reward_grants", ["campaign_id"])

def downgrade():
    op.drop_index("ix_puzzle_reward_grants_campaign_id", table_name="puzzle_reward_grants")
    op.drop_index("ix_puzzle_reward_grants_user_id", table_name="puzzle_reward_grants")
    op.drop_table("puzzle_reward_grants")
    op.drop_index("ix_puzzle_progress_campaign_id", table_name="puzzle_progress")
    op.drop_index("ix_puzzle_progress_user_id", table_name="puzzle_progress")
    op.drop_table("puzzle_progress")
