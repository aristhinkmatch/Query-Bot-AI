import asyncio
from typing import Any, Optional, Dict, List
from langchain.tools import Tool
from langchain_community.utilities import SQLDatabase
from langchain.prompts import PromptTemplate
from .config import settings
from .rag import RAGService
from .voice_validation import VoiceQueryRequest, VoiceResponseEnhancement, VoiceEnhancedQueryResponse, VoiceQueryContext, VoiceQueryPreprocessor, VoiceResponseFormatter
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

    async def process_voice_query_async(self, voice_request: VoiceQueryRequest, context: Optional[VoiceQueryContext] = None) -> VoiceEnhancedQueryResponse:
        """Process voice-transcribed query with voice-specific enhancements"""
        import time
        start_time = time.time()
        
        try:
            logger.info(f"Processing voice query: {voice_request.transcribed_text[:100]}...")
            
            # Step 1: Preprocess voice text
            preprocessing_result = VoiceQueryPreprocessor.preprocess_voice_text(
                voice_request.transcribed_text,
                voice_request.domain_context
            )
            
            # Step 2: Process with enhanced context if available
            enhanced_query = preprocessing_result['cleaned_text']
            
            # Add domain context if provided
            if voice_request.domain_context:
                enhanced_query = f"[{voice_request.domain_context.upper()}] {enhanced_query}"
            
            # Add session context if available
            if context and context.session_history:
                recent_context = self._extract_recent_context(context.session_history)
                enhanced_query = f"{recent_context} {enhanced_query}"
            
            # Step 3: Process the enhanced query
            query_result = await self.process_natural_language_query_async(enhanced_query)
            
            # Step 4: Get RAG enhancements if enabled
            rag_context = []
            if self.rag_enabled and self.rag_service:
                try:
                    rag_result = self.rag_service.get_relevant_context(enhanced_query)
                    rag_context = rag_result.get("schema_context", [])
                except Exception as e:
                    logger.warning(f"Failed to get RAG context for voice query: {e}")
            
            # Step 5: Format response for voice consumption
            enhancement = VoiceResponseEnhancement(
                voice_optimized_formatting=True,
                enable_rag_enhancement=self.rag_enabled,
                include_context_suggestions=True
            )
            
            # Create voice-optimized response
            voice_response = VoiceResponseFormatter.format_for_voice(query_result, enhancement)
            
            # Add RAG enhanced context
            if rag_context:
                voice_response.rag_enhanced_context = rag_context[:3]  # Top 3 context items
            
            # Add domain suggestions based on preprocessing
            if preprocessing_result['domain_terms']:
                domain_suggestions = self._generate_domain_suggestions(
                    preprocessing_result['domain_terms'],
                    preprocessing_result['intent']
                )
                voice_response.domain_suggestions = domain_suggestions
            
            # Add related queries based on intent
            related_queries = self._generate_related_queries(
                preprocessing_result['intent'],
                preprocessing_result['extracted_metrics']
            )
            voice_response.related_queries = related_queries
            
            # Calculate processing time and confidence
            processing_time = (time.time() - start_time) * 1000
            confidence_score = self._calculate_voice_confidence(voice_request, preprocessing_result)
            
            voice_response.processing_time_ms = processing_time
            voice_response.confidence_score = confidence_score
            
            logger.info(f"Voice query processed successfully in {processing_time:.2f}ms with confidence {confidence_score:.2f}")
            
            return voice_response
            
        except Exception as e:
            logger.error(f"Error processing voice query: {e}")
            raise Exception(f"Error processing voice query: {str(e)}")

    def _extract_recent_context(self, session_history: List[Dict[str, Any]]) -> str:
        """Extract context from recent session history"""
        if not session_history:
            return ""
        
        # Get last 3 queries for context
        recent_queries = session_history[-3:]
        context_parts = []
        
        for item in recent_queries:
            if isinstance(item, dict) and 'query' in item:
                context_parts.append(item['query'])
        
        return " ".join(context_parts[-2:])  # Last 2 queries for context

    def _generate_domain_suggestions(self, domain_terms: List[str], intent: str) -> List[str]:
        """Generate domain-specific suggestions based on extracted terms and intent"""
        
        suggestions = []
        
        # Intent-based suggestions
        intent_suggestions = {
            'summary': ['Tampilkan detail breakdown', 'Bandingkan periode sebelumnya', 'Ekspor ke CSV'],
            'comparison': ['Tampilkan tren histórica', 'Analisis penyebab perubahan', 'Proyeksi periode berikutnya'],
            'trend': ['Analisis pola musiman', 'Identifikasi anomali', 'Forecast berdasarkan tren'],
            'detail': ['Tampilkan rangkuman', 'Bandingkan dengan target', 'Buat alert otomatis'],
            'alert': ['Analisis penyebab', 'Rekomendasi tindakan', 'Setup monitoring'],
            'forecast': ['Validasi forecast', 'Analisis sensitivitas', 'Setup review berkala']
        }
        
        suggestions.extend(intent_suggestions.get(intent, ['Tampilkan informasi terkait', 'Buat analisis lanjutan']))
        
        # Domain term-based suggestions
        if 'production' in domain_terms or 'yield' in domain_terms:
            suggestions.extend(['Analisis produktivitas per blok', 'Faktor yang mempengaruhi hasil'])
        
        if 'financial' in domain_terms or 'revenue' in domain_terms:
            suggestions.extend(['Breakdown pendapatan', 'Analisis margin keuntungan'])
        
        return suggestions[:5]  # Limit to 5 suggestions

    def _generate_related_queries(self, intent: str, metrics: List[Dict[str, Any]]) -> List[str]:
        """Generate related queries based on intent and extracted metrics"""
        
        related_queries = []
        
        # Metric-based related queries
        for metric in metrics:
            unit = metric.get('unit', '')
            if 'ton' in unit:
                related_queries.append(f"Produksi dalam satuan ton per hectare")
                related_queries.append(f"Perbandingan hasil ton dengan tahun lalu")
            elif 'percent' in unit or '%' in unit:
                related_queries.append(f"Analisis perubahan persentase")
                related_queries.append(f"Faktor yang mempengaruhi perubahan")
        
        # Intent-based related queries
        if intent == 'summary':
            related_queries.extend([
                "Tampilkan breakdown detail",
                "Bandingkan dengan periode sebelumnya"
            ])
        elif intent == 'trend':
            related_queries.extend([
                "Proyeksi tren selanjutnya",
                "Identifikasi pola musiman"
            ])
        
        return related_queries[:3]  # Limit to 3 related queries

    def _calculate_voice_confidence(self, voice_request: VoiceQueryRequest, preprocessing_result: Dict[str, Any]) -> float:
        """Calculate confidence score for voice query processing"""
        
        confidence = 0.5  # Base confidence
        
        # Adjust based on voice confidence score
        if voice_request.voice_confidence_score:
            confidence += voice_request.voice_confidence_score * 0.3
        
        # Adjust based on text clarity (longer, well-formed queries get higher confidence)
        text_length = len(voice_request.transcribed_text)
        if text_length > 10:
            confidence += 0.1
        if text_length > 30:
            confidence += 0.1
        
        # Adjust based on domain context availability
        if voice_request.domain_context:
            confidence += 0.1
        
        # Adjust based on extracted terms (more domain terms = higher confidence)
        domain_terms_count = len(preprocessing_result.get('domain_terms', []))
        if domain_terms_count > 0:
            confidence += min(domain_terms_count * 0.05, 0.2)
        
        # Adjust based on intent recognition
        if preprocessing_result.get('intent') != 'general':
            confidence += 0.1
        
        return min(confidence, 1.0)  # Cap at 1.0

    def process_voice_query(self, voice_request: VoiceQueryRequest, context: Optional[VoiceQueryContext] = None) -> VoiceEnhancedQueryResponse:
        """Synchronous wrapper for voice query processing"""
        try:
            # Check if we're already in an async context
            try:
                loop = asyncio.get_running_loop()
                raise RuntimeError("Use process_voice_query_async in async context")
            except RuntimeError:
                # No running loop, safe to use asyncio.run()
                return asyncio.run(self.process_voice_query_async(voice_request, context))
        except Exception as e:
            logger.error(f"Error in synchronous voice query processing: {e}")
            # Return error response
            from .voice_validation import VoiceEnhancedQueryResponse
            return VoiceEnhancedQueryResponse(
                original_response={"error": str(e)},
                voice_optimizations={"error": True},
                voice_formatted_summary="Maaf, terjadi kesalahan saat memproses permintaan suara Anda.",
                processing_time_ms=0.0,
                confidence_score=0.0,
                voice_specific_tags=["error"]
            )