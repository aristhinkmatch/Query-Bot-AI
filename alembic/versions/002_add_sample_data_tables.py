"""Add sample data tables

Revision ID: 002
Revises: 001
Create Date: 2025-10-29 20:30:00.000000

"""
from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = '002'
down_revision: Union[str, None] = '001'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Create users table
    op.create_table('users',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('name', sa.String(length=100), nullable=False),
        sa.Column('email', sa.String(length=100), nullable=False),
        sa.Column('city', sa.String(length=50), nullable=True),
        sa.Column('age', sa.Integer(), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=True),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('email')
    )

    # Create products table
    op.create_table('products',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('name', sa.String(length=100), nullable=False),
        sa.Column('category', sa.String(length=50), nullable=True),
        sa.Column('price', sa.Numeric(10, 2), nullable=True),
        sa.Column('stock', sa.Integer(), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=True),
        sa.PrimaryKeyConstraint('id')
    )

    # Create orders table
    op.create_table('orders',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('user_id', sa.Integer(), nullable=True),
        sa.Column('total_amount', sa.Numeric(10, 2), nullable=True),
        sa.Column('status', sa.String(length=20), nullable=True),
        sa.Column('order_date', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=True),
        sa.ForeignKeyConstraint(['user_id'], ['users.id'], ),
        sa.PrimaryKeyConstraint('id')
    )

    # Create departments table
    op.create_table('departments',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('name', sa.String(length=100), nullable=False),
        sa.Column('budget', sa.Numeric(12, 2), nullable=True),
        sa.Column('location', sa.String(length=100), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=True),
        sa.PrimaryKeyConstraint('id')
    )

    # Create employees table
    op.create_table('employees',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('first_name', sa.String(length=50), nullable=False),
        sa.Column('last_name', sa.String(length=50), nullable=False),
        sa.Column('email', sa.String(length=100), nullable=False),
        sa.Column('department_id', sa.Integer(), nullable=True),
        sa.Column('salary', sa.Numeric(10, 2), nullable=True),
        sa.Column('hire_date', sa.Date(), nullable=True),
        sa.Column('position', sa.String(length=50), nullable=True),
        sa.Column('is_active', sa.Boolean(), server_default=sa.text('true'), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=True),
        sa.ForeignKeyConstraint(['department_id'], ['departments.id'], ),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('email')
    )

    # Create categories table
    op.create_table('categories',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('name', sa.String(length=100), nullable=False),
        sa.Column('parent_id', sa.Integer(), nullable=True),
        sa.Column('description', sa.Text(), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=True),
        sa.ForeignKeyConstraint(['parent_id'], ['categories.id'], ),
        sa.PrimaryKeyConstraint('id')
    )

    # Create sales_transactions table
    op.create_table('sales_transactions',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('product_id', sa.Integer(), nullable=True),
        sa.Column('user_id', sa.Integer(), nullable=True),
        sa.Column('quantity', sa.Integer(), nullable=False),
        sa.Column('unit_price', sa.Numeric(10, 2), nullable=True),
        sa.Column('total_amount', sa.Numeric(10, 2), nullable=True),
        sa.Column('discount_amount', sa.Numeric(10, 2), server_default=sa.text('0'), nullable=True),
        sa.Column('sale_date', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=True),
        sa.Column('payment_method', sa.String(length=20), nullable=True),
        sa.Column('status', sa.String(length=20), server_default=sa.text("'completed'"), nullable=True),
        sa.ForeignKeyConstraint(['product_id'], ['products.id'], ),
        sa.ForeignKeyConstraint(['user_id'], ['users.id'], ),
        sa.PrimaryKeyConstraint('id')
    )

    # Create product_reviews table
    op.create_table('product_reviews',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('product_id', sa.Integer(), nullable=True),
        sa.Column('user_id', sa.Integer(), nullable=True),
        sa.Column('rating', sa.Integer(), nullable=True),
        sa.Column('review_text', sa.Text(), nullable=True),
        sa.Column('helpful_count', sa.Integer(), server_default=sa.text('0'), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=True),
        sa.CheckConstraint('rating >= 1 AND rating <= 5', name='product_reviews_rating_check'),
        sa.ForeignKeyConstraint(['product_id'], ['products.id'], ),
        sa.ForeignKeyConstraint(['user_id'], ['users.id'], ),
        sa.PrimaryKeyConstraint('id')
    )

    # Create inventory_movements table
    op.create_table('inventory_movements',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('product_id', sa.Integer(), nullable=True),
        sa.Column('movement_type', sa.String(length=20), nullable=True),
        sa.Column('quantity', sa.Integer(), nullable=True),
        sa.Column('reference_number', sa.String(length=50), nullable=True),
        sa.Column('notes', sa.Text(), nullable=True),
        sa.Column('movement_date', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=True),
        sa.ForeignKeyConstraint(['product_id'], ['products.id'], ),
        sa.PrimaryKeyConstraint('id')
    )

    # Create customer_analytics table
    op.create_table('customer_analytics',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('user_id', sa.Integer(), nullable=True),
        sa.Column('metric_name', sa.String(length=50), nullable=True),
        sa.Column('metric_value', sa.Numeric(10, 2), nullable=True),
        sa.Column('recorded_date', sa.Date(), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=True),
        sa.ForeignKeyConstraint(['user_id'], ['users.id'], ),
        sa.PrimaryKeyConstraint('id')
    )

    # Create views
    op.execute("""
        CREATE OR REPLACE VIEW sales_summary AS
        SELECT
            p.name AS product_name,
            p.category,
            COUNT(st.id) AS total_sales,
            SUM(st.quantity) AS total_quantity_sold,
            SUM(st.total_amount) AS total_revenue,
            AVG(st.total_amount) AS avg_transaction_value,
            SUM(st.discount_amount) AS total_discounts
        FROM products p
        LEFT JOIN sales_transactions st ON p.id = st.product_id
        WHERE st.status = 'completed'
        GROUP BY p.id, p.name, p.category
        ORDER BY total_revenue DESC;
    """)

    op.execute("""
        CREATE OR REPLACE VIEW department_summary AS
        SELECT
            d.name AS department_name,
            d.location,
            d.budget,
            COUNT(e.id) AS employee_count,
            AVG(e.salary) AS avg_salary,
            SUM(e.salary) AS total_salaries,
            MAX(e.salary) AS highest_salary,
            MIN(e.salary) AS lowest_salary
        FROM departments d
        LEFT JOIN employees e ON d.id = e.department_id
        WHERE e.is_active = true
        GROUP BY d.id, d.name, d.location, d.budget
        ORDER BY total_salaries DESC;
    """)

    op.execute("""
        CREATE OR REPLACE VIEW top_customers AS
        SELECT
            u.id,
            u.name,
            u.email,
            u.city,
            COUNT(DISTINCT st.id) AS total_orders,
            SUM(st.quantity) AS total_items_purchased,
            SUM(st.total_amount) AS total_spent,
            AVG(st.total_amount) AS avg_order_value,
            MAX(st.sale_date) AS last_purchase_date
        FROM users u
        LEFT JOIN sales_transactions st ON u.id = st.user_id
        WHERE st.status = 'completed'
        GROUP BY u.id, u.name, u.email, u.city
        ORDER BY total_spent DESC;
    """)


def downgrade() -> None:
    # Drop views
    op.execute("DROP VIEW IF EXISTS top_customers;")
    op.execute("DROP VIEW IF EXISTS department_summary;")
    op.execute("DROP VIEW IF EXISTS sales_summary;")

    # Drop tables in reverse order (respecting foreign keys)
    op.drop_table('customer_analytics')
    op.drop_table('inventory_movements')
    op.drop_table('product_reviews')
    op.drop_table('sales_transactions')
    op.drop_table('categories')
    op.drop_table('employees')
    op.drop_table('departments')
    op.drop_table('orders')
    op.drop_table('products')
    op.drop_table('users')
