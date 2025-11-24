from datetime import datetime, timedelta
from fastapi import FastAPI, Depends, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy.orm import Session
from sqlalchemy import desc
from .database import get_db, engine, Base
from .models import Query, AnalyticsResult
from .agent import QueryAgent
from .analytics import AnalyticsEngine
from .config import settings
from .auth import get_api_key
from .middleware import LoggingMiddleware, RateLimitMiddleware
from .cache import cached
from .validation import QueryRequest, AnalyticsRequest, PaginationParams
from .voice_validation import VoiceQueryRequest, VoiceQueryContext
from .exceptions import (
    QueryBotException,
    create_http_exception,
    ValidationException,
    DatabaseException,
    AIProcessingException,
    ResourceNotFoundException
)
import logging

# Create database tables
Base.metadata.create_all(bind=engine)

# Configure logging
logging.basicConfig(
    level=logging.INFO if not settings.debug else logging.DEBUG,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)

logger = logging.getLogger(__name__)

app = FastAPI(
    title="Agentic AI Query Platform",
    version="1.0.0",
    debug=settings.debug
)

# Global exception handler
@app.exception_handler(QueryBotException)
async def querybot_exception_handler(request: Request, exc: QueryBotException):
    """Global handler for QueryBot exceptions"""
    logger.error(f"QueryBotException: {exc.message}", extra={
        "error_code": exc.error_code,
        "status_code": exc.status_code,
        "details": exc.details
    })
    return JSONResponse(
        status_code=exc.status_code,
        content={
            "error": exc.message,
            "error_code": exc.error_code,
            "details": exc.details
        }
    )

@app.exception_handler(Exception)
async def general_exception_handler(request: Request, exc: Exception):
    """Global handler for unexpected exceptions"""
    logger.error(f"Unexpected error: {str(exc)}", exc_info=True)
    return JSONResponse(
        status_code=500,
        content={
            "error": "An unexpected error occurred",
            "error_code": "INTERNAL_SERVER_ERROR",
            "details": None
        }
    )

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "DELETE", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type", "X-Requested-With"],
    expose_headers=["X-Process-Time"],
)

# Add custom middleware
app.add_middleware(LoggingMiddleware)
app.add_middleware(
    RateLimitMiddleware,
    requests_per_minute=60,  # 60 requests per minute per user/IP
    requests_per_hour=1000,  # 1000 requests per hour per user/IP
    requests_per_day=10000   # 10000 requests per day per user/IP
)

# Request/Response models are now in validation.py

# Global agent and analytics instances initialized on startup
agent = None
analytics = None

@app.on_event("startup")
async def startup_event():
    """Initialize global components on application startup"""
    global agent, analytics
    agent = QueryAgent()
    analytics = AnalyticsEngine()

def get_agent() -> QueryAgent:
    global agent
    return agent

def get_analytics() -> AnalyticsEngine:
    global analytics
    return analytics

@app.post("/query")
async def process_query(
    request: QueryRequest,
    db: Session = Depends(get_db),
    api_key: str = Depends(get_api_key)
):
    """Process natural language query"""
    try:
        agent_instance = get_agent()
        result = await agent_instance.process_natural_language_query_async(request.natural_language_query)

        # Save to database
        try:
            db_query = Query(
                natural_language_query=result["natural_language_query"],
                generated_sql=result["generated_sql"],
                result=result["result"]
            )
            db.add(db_query)
            db.commit()
            db.refresh(db_query)
        except Exception as db_error:
            raise DatabaseException(f"Failed to save query: {str(db_error)}")

        return {
            "query_id": db_query.id,
            "generated_sql": result["generated_sql"],
            "result": result["result"]
        }
    except QueryBotException:
        raise  # Re-raise QueryBot exceptions for proper handling
    except Exception as e:
        raise AIProcessingException(f"Failed to process query: {str(e)}")

@app.post("/voice/query")
async def process_voice_query(
    request: VoiceQueryRequest,
    context: VoiceQueryContext = None,
    db: Session = Depends(get_db),
    api_key: str = Depends(get_api_key)
):
    """Process voice-transcribed query with voice-specific enhancements"""
    try:
        agent_instance = get_agent()
        voice_result = agent_instance.process_voice_query(request, context)

        # Save voice query to database for tracking
        try:
            db_query = Query(
                natural_language_query=request.transcribed_text,
                generated_sql=voice_result.original_response.get("generated_sql", ""),
                result=str(voice_result.original_response.get("result", ""))
            )
            db.add(db_query)
            db.commit()
            db.refresh(db_query)
        except Exception as db_error:
            logger.warning(f"Failed to save voice query to database: {db_error}")
            # Don't fail the request if database save fails

        return {
            "voice_response": {
                "summary": voice_result.voice_formatted_summary,
                "key_metrics": voice_result.key_metrics_extracted,
                "action_items": voice_result.action_items,
                "rag_context": voice_result.rag_enhanced_context,
                "domain_suggestions": voice_result.domain_suggestions,
                "related_queries": voice_result.related_queries,
                "processing_time_ms": voice_result.processing_time_ms,
                "confidence_score": voice_result.confidence_score,
                "tags": voice_result.voice_specific_tags
            },
            "original_response": voice_result.original_response,
            "query_id": db_query.id if 'db_query' in locals() else None
        }
    except QueryBotException:
        raise  # Re-raise QueryBot exceptions for proper handling
    except Exception as e:
        logger.error(f"Failed to process voice query: {str(e)}", exc_info=True)
        raise AIProcessingException(f"Failed to process voice query: {str(e)}")

@app.post("/analytics")
async def perform_analytics(
    request: AnalyticsRequest,
    db: Session = Depends(get_db),
    api_key: str = Depends(get_api_key)
):
    """Perform analytics on query results"""
    try:
        # Get query result from database
        query = db.query(Query).filter(Query.id == request.query_id).first()
        if not query:
            raise ResourceNotFoundException("Query", request.query_id)

        # Perform analysis
        try:
            analytics_instance = get_analytics()
            analysis_result = analytics_instance.perform_analysis(query.result, request.analysis_type)
        except Exception as ai_error:
            raise AIProcessingException(f"Failed to perform analytics: {str(ai_error)}")

        # Save analytics result
        try:
            db_analytics = AnalyticsResult(
                query_id=request.query_id,
                analysis_type=request.analysis_type,
                result_data=str(analysis_result),
                visualization_url=""  # Could store URL if saving to cloud storage
            )
            db.add(db_analytics)
            db.commit()
            db.refresh(db_analytics)
        except Exception as db_error:
            raise DatabaseException(f"Failed to save analytics result: {str(db_error)}")

        return {
            "analytics_id": db_analytics.id,
            "analysis": analysis_result
        }
    except QueryBotException:
        raise  # Re-raise QueryBot exceptions for proper handling
    except Exception as e:
        raise AIProcessingException(f"Failed to perform analytics: {str(e)}")

@app.get("/queries")
@cached(ttl_seconds=60)  # Cache for 1 minute
async def get_queries(
    pagination: PaginationParams = Depends(),
    db: Session = Depends(get_db),
    api_key: str = Depends(get_api_key)
):
    """Get paginated list of queries"""
    offset = (pagination.page - 1) * pagination.per_page

    total = db.query(Query).count()
    queries = (
        db.query(Query)
        .order_by(desc(Query.created_at))
        .offset(offset)
        .limit(pagination.per_page)
        .all()
    )

    return {
        "queries": [
            {
                "id": q.id,
                "query": q.natural_language_query,
                "created_at": q.created_at,
                "has_result": bool(q.result)
            }
            for q in queries
        ],
        "pagination": {
            "page": pagination.page,
            "per_page": pagination.per_page,
            "total": total,
            "pages": (total + pagination.per_page - 1) // pagination.per_page
        }
    }

@app.get("/health")
async def health_check(db: Session = Depends(get_db)):
    """Health check endpoint with database connectivity test"""
    try:
        # Test database connection
        db.execute("SELECT 1")
        db_status = "healthy"
    except Exception:
        db_status = "unhealthy"

    return {
        "status": "healthy" if db_status == "healthy" else "degraded",
        "database": db_status,
        "timestamp": datetime.utcnow().isoformat() + "Z"
    }

@app.get("/stats")
async def get_stats(
    db: Session = Depends(get_db),
    api_key: str = Depends(get_api_key)
):
    """Get platform statistics"""
    total_queries = db.query(Query).count()
    total_analytics = db.query(AnalyticsResult).count()

    # Recent activity (last 24 hours)
    cutoff_date = datetime.utcnow() - timedelta(days=1)
    recent_queries = db.query(Query).filter(
        Query.created_at >= cutoff_date
    ).count()

    return {
        "total_queries": total_queries,
        "total_analytics": total_analytics,
        "recent_queries": recent_queries
    }

# RAG Management Endpoints

@app.get("/rag/health")
async def rag_health_check(api_key: str = Depends(get_api_key)):
    """Check RAG service health status"""
    try:
        agent_instance = get_agent()

        if not agent_instance.rag_enabled or not agent_instance.rag_service:
            return {
                "status": "disabled",
                "message": "RAG service is not enabled",
                "timestamp": datetime.utcnow().isoformat() + "Z"
            }

        # Try to perform a simple operation to verify connectivity
        try:
            # Check if collections exist
            collections_info = agent_instance.rag_service.client.get_collections()
            return {
                "status": "healthy",
                "rag_enabled": True,
                "collections": len(collections_info.collections),
                "timestamp": datetime.utcnow().isoformat() + "Z"
            }
        except Exception as e:
            return {
                "status": "unhealthy",
                "rag_enabled": True,
                "error": str(e),
                "timestamp": datetime.utcnow().isoformat() + "Z"
            }
    except Exception as e:
        return {
            "status": "error",
            "error": str(e),
            "timestamp": datetime.utcnow().isoformat() + "Z"
        }

@app.post("/rag/reindex")
async def reindex_schema(api_key: str = Depends(get_api_key)):
    """Manually re-index database schema into RAG vector database"""
    try:
        agent_instance = get_agent()

        if not agent_instance.rag_enabled or not agent_instance.rag_service:
            raise ValidationException("RAG service is not enabled")

        # Re-index schema
        agent_instance._index_schema()

        return {
            "status": "success",
            "message": "Schema re-indexed successfully",
            "timestamp": datetime.utcnow().isoformat() + "Z"
        }
    except QueryBotException:
        raise
    except Exception as e:
        raise AIProcessingException(f"Failed to re-index schema: {str(e)}")

@app.get("/rag/stats")
async def get_rag_stats(api_key: str = Depends(get_api_key)):
    """Get RAG service statistics"""
    try:
        agent_instance = get_agent()

        if not agent_instance.rag_enabled or not agent_instance.rag_service:
            return {
                "rag_enabled": False,
                "message": "RAG service is not enabled"
            }

        # Get collection statistics
        try:
            schema_collection = agent_instance.rag_service.client.get_collection("db_schema")
            queries_collection = agent_instance.rag_service.client.get_collection("query_examples")

            return {
                "rag_enabled": True,
                "schema_entries": schema_collection.points_count,
                "query_examples": queries_collection.points_count,
                "vector_size": schema_collection.config.params.vectors.size,
                "distance_metric": schema_collection.config.params.vectors.distance.value,
                "timestamp": datetime.utcnow().isoformat() + "Z"
            }
        except Exception as e:
            logger.error(f"Error getting RAG stats: {e}")
            return {
                "rag_enabled": True,
                "error": str(e),
                "timestamp": datetime.utcnow().isoformat() + "Z"
            }
    except Exception as e:
        raise AIProcessingException(f"Failed to get RAG stats: {str(e)}")

@app.delete("/rag/clear")
async def clear_rag_collections(
    collection: str = None,
    api_key: str = Depends(get_api_key)
):
    """Clear RAG collections (admin operation)

    Args:
        collection: Optional. Specify 'schema' or 'queries' to clear specific collection.
                   If not specified, clears both collections.
    """
    try:
        agent_instance = get_agent()

        if not agent_instance.rag_enabled or not agent_instance.rag_service:
            raise ValidationException("RAG service is not enabled")

        cleared = []

        if collection is None or collection == "schema":
            agent_instance.rag_service.client.delete_collection("db_schema")
            agent_instance.rag_service.client.recreate_collection(
                collection_name="db_schema",
                vectors_config={
                    "size": 384,
                    "distance": "Cosine"
                }
            )
            cleared.append("schema")

        if collection is None or collection == "queries":
            agent_instance.rag_service.client.delete_collection("query_examples")
            agent_instance.rag_service.client.recreate_collection(
                collection_name="query_examples",
                vectors_config={
                    "size": 384,
                    "distance": "Cosine"
                }
            )
            cleared.append("queries")

        return {
            "status": "success",
            "cleared_collections": cleared,
            "message": f"Cleared {', '.join(cleared)} collection(s)",
            "timestamp": datetime.utcnow().isoformat() + "Z"
        }
    except QueryBotException:
        raise
    except Exception as e:
        raise AIProcessingException(f"Failed to clear RAG collections: {str(e)}")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        app,
        host=settings.api_host,
        port=settings.api_port,
        reload=settings.debug
    )