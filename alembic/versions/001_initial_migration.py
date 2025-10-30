"""Initial migration

Revision ID: 001
Revises:
Create Date: 2024-01-01 00:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision: str = '001'
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Create queries table
    op.create_table('queries',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('natural_language_query', sa.Text(), nullable=False),
        sa.Column('generated_sql', sa.Text(), nullable=True),
        sa.Column('result', sa.Text(), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=True),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_queries_id'), 'queries', ['id'], unique=False)

    # Create analytics_results table
    op.create_table('analytics_results',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('query_id', sa.Integer(), nullable=True),
        sa.Column('analysis_type', sa.String(length=50), nullable=True),
        sa.Column('result_data', sa.Text(), nullable=True),
        sa.Column('visualization_url', sa.String(length=500), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=True),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_analytics_results_id'), 'analytics_results', ['id'], unique=False)
    op.create_index(op.f('ix_analytics_results_query_id'), 'analytics_results', ['query_id'], unique=False)


def downgrade() -> None:
    op.drop_index(op.f('ix_analytics_results_query_id'), table_name='analytics_results')
    op.drop_index(op.f('ix_analytics_results_id'), table_name='analytics_results')
    op.drop_table('analytics_results')
    op.drop_index(op.f('ix_queries_id'), table_name='queries')
    op.drop_table('queries')