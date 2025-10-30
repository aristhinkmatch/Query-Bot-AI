#!/usr/bin/env python3
"""Database seeding script for development"""

from src.database import SessionLocal, engine, Base
from src.models import Query, AnalyticsResult
import random
from datetime import datetime, timedelta

def seed_database():
    """Seed database with sample data"""
    Base.metadata.create_all(bind=engine)

    db = SessionLocal()

    try:
        # Clear existing data
        db.query(AnalyticsResult).delete()
        db.query(Query).delete()
        db.commit()

        # Add sample queries
        sample_queries = [
            {
                "natural_language_query": "Show me all users",
                "generated_sql": "SELECT * FROM users",
                "result": '[{"id": 1, "name": "Alice"}, {"id": 2, "name": "Bob"}]'
            },
            {
                "natural_language_query": "What are the sales figures for last month?",
                "generated_sql": "SELECT SUM(amount) FROM sales WHERE date >= '2023-10-01'",
                "result": '[{"sum": 15420.50}]'
            }
        ]

        for q in sample_queries:
            query = Query(**q)
            db.add(query)
            db.commit()
            db.refresh(query)

            # Add corresponding analytics
            analytics = AnalyticsResult(
                query_id=query.id,
                analysis_type="basic",
                result_data='{"data_shape": [2, 2], "statistics": {"sum": {"mean": 15420.5}}}',
                visualization_url=""
            )
            db.add(analytics)

        db.commit()
        print("Database seeded successfully!")

    except Exception as e:
        db.rollback()
        print(f"Error seeding database: {e}")
    finally:
        db.close()

if __name__ == "__main__":
    seed_database()