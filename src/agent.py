import asyncio
from typing import Any, Optional
from langchain.tools import Tool
from langchain_community.utilities import SQLDatabase
from langchain.prompts import PromptTemplate
from .config import settings
from .rag import RAGService
import logging

logger = logging.getLogger(__name__)

class QueryAgent:
    def __init__(self, enable_rag: bool = True):
        """
        Initialize QueryAgent with optional RAG enhancement

        Args:
            enable_rag: Whether to enable RAG (default: True)
        """
        # Initialize RAG service if enabled
        self.rag_service: Optional[RAGService] = None
        self.rag_enabled = enable_rag and (settings.qdrant_url is not None or True)

        if self.rag_enabled:
            try:
                logger.info("Initializing RAG service...")
                self.rag_service = RAGService()
                logger.info("RAG service initialized successfully")
            except Exception as e:
                logger.warning(f"Failed to initialize RAG service: {e}. Continuing without RAG.")
                self.rag_enabled = False

        # Initialize LLM based on the configured provider
        if settings.ai_provider == "qroq" and settings.qroq_api_key:
            from langchain_openai import OpenAI
            self.llm = OpenAI(
                model="gpt-3.5-turbo-instruct",  # Using a standard model name
                api_key=settings.qroq_api_key,
                base_url=settings.qroq_api_base or "https://api.qroq.com/v1",  # Placeholder API base
                temperature=0,
                # Remove potentially problematic parameters
            )
        elif settings.ai_provider == "openai" and settings.openai_api_key:
            from langchain_openai import OpenAI
            self.llm = OpenAI(
                model="gpt-3.5-turbo-instruct",  # Default OpenAI model
                api_key=settings.openai_api_key,
                temperature=0
            )
        elif settings.ai_provider == "gemini" and settings.gemini_api_key:
            # Google Gemini implementation (requires compatible versions)
            try:
                import google.generativeai as genai
                from langchain_google_genai import ChatGoogleGenerativeAI
                genai.configure(api_key=settings.gemini_api_key)
                self.llm = ChatGoogleGenerativeAI(
                    model="gemini-pro",
                    google_api_key=settings.gemini_api_key,
                    temperature=0
                )
            except ImportError:
                raise ImportError("Please install google-generativeai and langchain-google-genai packages")
        elif settings.ai_provider == "groq" and settings.groq_api_key:
            # Groq implementation
            try:
                from langchain_groq import ChatGroq
                self.llm = ChatGroq(
                    model="qwen/qwen3-32b",
                    api_key=settings.groq_api_key,
                    temperature=0
                )
            except ImportError:
                raise ImportError("Please install langchain-groq package")
        else:
            # Fallback to OpenAI if no specific provider is configured or available
            if settings.openai_api_key:
                from langchain_openai import OpenAI
                self.llm = OpenAI(
                    model="gpt-3.5-turbo-instruct",
                    api_key=settings.openai_api_key,
                    temperature=0
                )
            else:
                raise ValueError("No valid AI provider configuration found. Please set appropriate API keys in your environment.")
        
        self.db = SQLDatabase.from_uri(settings.database_url)

        # Cache the schema information for performance
        self.schema_info = self.db.get_table_info()

        # Index schema in RAG if enabled
        if self.rag_enabled and self.rag_service:
            try:
                logger.info("Indexing database schema in RAG...")
                self._index_schema()
                logger.info("Schema indexed successfully")
            except Exception as e:
                logger.error(f"Failed to index schema: {e}")

        # Define tools
        self.query_tool = Tool(
            name="SQL_Query",
            func=self.execute_query,
            description="Execute SQL queries on the database"
        )

    def _index_schema(self):
        """Index database schema into RAG vector database"""
        if not self.rag_service:
            return

        # Get table names
        tables = self.db.get_usable_table_names()

        for table in tables:
            try:
                # Get detailed schema for this table
                table_info = self.db.get_table_info_no_throw([table])
                if table_info:
                    self.rag_service.add_schema_to_vector_db(table, table_info)
            except Exception as e:
                logger.warning(f"Failed to index table {table}: {e}")

    async def execute_query_async(self, query: str) -> str:
        """Execute SQL query asynchronously"""
        try:
            # Run blocking database operation in thread pool
            loop = asyncio.get_event_loop()
            result = await loop.run_in_executor(
                None, lambda: self.db.run(query)
            )
            return str(result)
        except Exception as e:
            return f"Error executing query: {str(e)}"

    async def generate_sql_async(self, prompt: str) -> str:
        """Generate SQL from prompt asynchronously"""
        try:
            # Run blocking LLM operation in thread pool
            loop = asyncio.get_event_loop()
            response = await loop.run_in_executor(
                None, lambda: self.llm.invoke(prompt)
            )

            # Extract content based on response type
            # Chat models return objects with .content attribute
            if hasattr(response, 'content'):
                content = str(response.content)
            # Completion models return strings directly
            else:
                content = str(response)

            # Clean up the response - remove <think> tags if present
            import re
            # Remove everything between <think> and </think> tags
            content = re.sub(r'<think>.*?</think>', '', content, flags=re.DOTALL)

            # Strip whitespace first
            content = content.strip()

            # Remove common prefixes that models add (more aggressive)
            content = re.sub(r'^(SQL QUERY:|SQL:|Query:|Answer:|Here is the SQL query:)\s*', '', content, flags=re.IGNORECASE | re.MULTILINE)

            # If still starts with these patterns after strip, remove them
            prefixes = ['SQL QUERY:', 'SQL:', 'Query:', 'Answer:', 'Here is']
            for prefix in prefixes:
                if content.upper().startswith(prefix.upper()):
                    content = content[len(prefix):].strip()
                    if content.startswith(':'):
                        content = content[1:].strip()
                    break

            # Final strip
            content = content.strip()

            return content
        except Exception as e:
            raise Exception(f"Error generating SQL: {str(e)}")

    def execute_query(self, query: str) -> str:
        """Synchronous SQL query execution (required by Tool interface)"""
        try:
            result = self.db.run(query)
            return str(result)
        except Exception as e:
            return f"Error executing query: {str(e)}"

    async def process_natural_language_query_async(self, nl_query: str) -> dict:
        """Process natural language query asynchronously and return structured result"""
        try:
            # Get RAG context if enabled
            rag_context = ""
            similar_examples = []

            if self.rag_enabled and self.rag_service:
                try:
                    logger.info("Retrieving RAG context for query...")
                    context = self.rag_service.get_relevant_context(nl_query)

                    # Build schema context from RAG
                    if context.get("schema_context"):
                        rag_context = "\n\nRELEVANT SCHEMA INFORMATION:\n"
                        for i, schema in enumerate(context["schema_context"][:3], 1):
                            rag_context += f"\n{i}. {schema}\n"

                    # Build similar query examples
                    similar_examples = context.get("query_examples", [])
                    if similar_examples:
                        rag_context += "\n\nSIMILAR QUERY EXAMPLES (for reference):\n"
                        for i, example in enumerate(similar_examples, 1):
                            if example.get("score", 0) > 0.7:  # Only high similarity
                                rag_context += f"\nExample {i}:\n"
                                rag_context += f"  Natural: {example['natural_query']}\n"
                                rag_context += f"  SQL: {example['sql_query']}\n"

                    logger.info(f"Retrieved {len(context.get('schema_context', []))} schema contexts and {len(similar_examples)} similar queries")
                except Exception as e:
                    logger.warning(f"Failed to retrieve RAG context: {e}. Continuing without RAG enhancement.")

            # Create optimized prompt with explicit instructions
            prompt = f"""You are a SQL query generator. Convert natural language to SQL using ONLY the exact table and column names provided below.

DATABASE SCHEMA:
{self.schema_info}
{rag_context}

IMPORTANT RULES:
1. Use ONLY table names and column names that appear in the schema above
2. Do NOT invent or assume table names (e.g., if you see "sales_transactions", don't use "sales")
3. Do NOT invent or assume column names (e.g., if you see "first_name" and "last_name", don't use "name")
4. For relationships, check foreign keys in the schema
5. If similar examples are provided above, use them as reference for query patterns
6. Return ONLY the SQL query, no explanations

NATURAL LANGUAGE QUERY: {nl_query}

SQL QUERY:"""

            # Generate SQL asynchronously
            sql_query = await self.generate_sql_async(prompt)

            # Execute the query asynchronously
            result = await self.execute_query_async(sql_query.strip())

            # Store successful query in RAG for learning
            if self.rag_enabled and self.rag_service and not result.startswith("Error"):
                try:
                    # Extract table names from the full schema info for context
                    table_context = ", ".join(self.db.get_usable_table_names())
                    self.rag_service.add_query_example(nl_query, sql_query.strip(), table_context)
                    logger.info("Query example stored in RAG for future learning")
                except Exception as e:
                    logger.warning(f"Failed to store query example in RAG: {e}")

            return {
                "natural_language_query": nl_query,
                "generated_sql": sql_query.strip(),
                "result": result,
                "rag_enhanced": self.rag_enabled and self.rag_service is not None
            }
        except Exception as e:
            raise Exception(f"Error processing query: {str(e)}")

    def process_natural_language_query(self, nl_query: str) -> dict:
        """Synchronous wrapper for backward compatibility"""
        try:
            # Check if we're already in an async context
            try:
                loop = asyncio.get_running_loop()
                # We're in an async context, use await
                raise RuntimeError("Use process_natural_language_query_async in async context")
            except RuntimeError:
                # No running loop, safe to use asyncio.run()
                return asyncio.run(self.process_natural_language_query_async(nl_query))
        except Exception as e:
            return {
                "natural_language_query": nl_query,
                "generated_sql": "",
                "result": f"Error: {str(e)}"
            }