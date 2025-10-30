#!/usr/bin/env python3
"""Agent testing script"""

from src.agent import QueryAgent
from unittest.mock import patch

def test_agent_responses():
    """Test agent with predefined queries"""
    agent = QueryAgent()

    test_queries = [
        "Show me all users",
        "What is the total sales amount?",
        "Find customers with orders over $100"
    ]

    print("Testing AI Agent Responses:")
    print("=" * 50)

    for query in test_queries:
        print(f"\nQuery: {query}")

        # Mock the database and LLM calls for testing
        with patch.object(agent.db, 'get_table_info', return_value="users(id, name, email)\nsales(id, amount, customer_id)"), \
             patch.object(agent.llm, 'predict', return_value=f"SELECT * FROM users WHERE name LIKE '%{query.split()[-1]}%'"), \
             patch.object(agent.db, 'run', return_value="Mock database result"):

            try:
                result = agent.process_natural_language_query(query)
                print(f"Generated SQL: {result['generated_sql']}")
                print(f"Result: {result['result']}")
                print("✓ Success")
            except Exception as e:
                print(f"✗ Error: {e}")

if __name__ == "__main__":
    test_agent_responses()