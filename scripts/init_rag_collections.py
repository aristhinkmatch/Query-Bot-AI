#!/usr/bin/env python3
"""
Initialize RAG Collections and Seed with Examples
This script can be run directly: python scripts/init_rag_collections.py
"""
import sys
import os

# Add project root to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.config import settings
from src.rag import RAGService
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def main():
    print("=" * 60)
    print("RAG Collections Initialization")
    print("=" * 60)
    print()

    try:
        print("✅ Initializing RAG service...")
        rag = RAGService()
        print("✅ RAG service initialized")
        print(f"✅ Collections created: db_schema, query_examples")

        # Seed with common query examples
        print("\n📚 Seeding common query examples...")

        common_examples = [
            {
                "natural": "Show me all users",
                "sql": "SELECT * FROM users;",
                "context": "users"
            },
            {
                "natural": "Count total number of orders",
                "sql": "SELECT COUNT(*) as total_orders FROM orders;",
                "context": "orders"
            },
            {
                "natural": "Get top 10 customers by spending",
                "sql": "SELECT u.name, SUM(o.total_amount) as total_spent FROM users u JOIN orders o ON u.id = o.user_id GROUP BY u.id, u.name ORDER BY total_spent DESC LIMIT 10;",
                "context": "users, orders"
            },
            {
                "natural": "List all products with low stock",
                "sql": "SELECT name, stock, price FROM products WHERE stock < 10 ORDER BY stock ASC;",
                "context": "products"
            },
            {
                "natural": "Show sales summary for last month",
                "sql": "SELECT DATE(sale_date) as date, COUNT(*) as num_sales, SUM(total_amount) as revenue FROM sales_transactions WHERE sale_date >= CURRENT_DATE - INTERVAL '30 days' GROUP BY DATE(sale_date) ORDER BY date;",
                "context": "sales_transactions"
            },
            {
                "natural": "Get average employee salary by department",
                "sql": "SELECT d.name as department, AVG(e.salary) as avg_salary, COUNT(e.id) as num_employees FROM departments d JOIN employees e ON d.id = e.department_id WHERE e.is_active = true GROUP BY d.id, d.name ORDER BY avg_salary DESC;",
                "context": "departments, employees"
            },
            {
                "natural": "Find products with highest ratings",
                "sql": "SELECT p.name, AVG(pr.rating) as avg_rating, COUNT(pr.id) as num_reviews FROM products p JOIN product_reviews pr ON p.id = pr.product_id GROUP BY p.id, p.name HAVING COUNT(pr.id) >= 3 ORDER BY avg_rating DESC LIMIT 10;",
                "context": "products, product_reviews"
            },
            {
                "natural": "Show recent orders that are still pending",
                "sql": "SELECT o.id, u.name as customer, o.total_amount, o.status, o.order_date FROM orders o JOIN users u ON o.user_id = u.id WHERE o.status = 'pending' AND o.order_date >= CURRENT_DATE - INTERVAL '7 days' ORDER BY o.order_date DESC;",
                "context": "orders, users"
            },
            {
                "natural": "Calculate total revenue by product category",
                "sql": "SELECT p.category, SUM(st.total_amount) as total_revenue, COUNT(st.id) as num_sales FROM products p JOIN sales_transactions st ON p.id = st.product_id WHERE st.status = 'completed' GROUP BY p.category ORDER BY total_revenue DESC;",
                "context": "products, sales_transactions"
            },
            {
                "natural": "List employees hired in the last year",
                "sql": "SELECT first_name, last_name, position, hire_date, salary FROM employees WHERE hire_date >= CURRENT_DATE - INTERVAL '1 year' ORDER BY hire_date DESC;",
                "context": "employees"
            }
        ]

        for i, example in enumerate(common_examples, 1):
            rag.add_query_example(
                example["natural"],
                example["sql"],
                example["context"]
            )
            print(f"  {i}. Added: {example['natural']}")

        print(f"\n✅ Seeded {len(common_examples)} query examples")
        print("\n🎉 RAG initialization complete!")
        print()
        print("Next steps:")
        print("  • Start the application: ./start_dev.sh")
        print("  • Check RAG health: curl http://localhost:8000/rag/health")
        print("  • View RAG stats: curl http://localhost:8000/rag/stats")
        print()
        return 0

    except Exception as e:
        print(f"\n❌ Error: {e}")
        import traceback
        traceback.print_exc()
        return 1

if __name__ == "__main__":
    sys.exit(main())
