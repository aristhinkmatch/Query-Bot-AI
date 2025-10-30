import time
import logging
from typing import Dict, List
from fastapi import Request, Response, HTTPException, status
from starlette.middleware.base import BaseHTTPMiddleware

logger = logging.getLogger(__name__)

class LoggingMiddleware(BaseHTTPMiddleware):
    """Enhanced middleware for request logging and performance monitoring"""

    async def dispatch(self, request: Request, call_next):
        start_time = time.time()
        client_ip = request.client.host if request.client else "unknown"
        
        # Log request with more context
        logger.info(f"Request: {request.method} {request.url} from {client_ip}")

        try:
            response = await call_next(request)

            # Calculate processing time
            process_time = time.time() - start_time

            # Log response with duration
            logger.info(f"Response: {response.status_code} - {process_time:.3f}s from {client_ip}")

            # Add processing time header
            response.headers["X-Process-Time"] = str(process_time)

            return response

        except Exception as e:
            process_time = time.time() - start_time
            logger.error(f"Request failed after {process_time:.3f}s from {client_ip}: {str(e)}")
            raise

class RateLimitMiddleware(BaseHTTPMiddleware):
    """Enhanced rate limiting middleware with support for IP and user-based limiting"""

    def __init__(self, app, requests_per_minute: int = 60, requests_per_hour: int = 1000,
                 requests_per_day: int = 10000):
        super().__init__(app)
        self.requests_per_minute = requests_per_minute
        self.requests_per_hour = requests_per_hour
        self.requests_per_day = requests_per_day
        self.requests: Dict[str, Dict[str, List[float]]] = {}
        self.last_cleanup = time.time()

    def _get_client_identifier(self, request: Request) -> str:
        """Get client identifier for rate limiting"""
        # Try to get API key from Authorization header first
        auth_header = request.headers.get("Authorization")
        if auth_header and auth_header.startswith("Bearer "):
            return f"user:{auth_header[7:]}"  # Remove "Bearer " prefix
        
        # Fallback to IP-based limiting
        client_ip = request.client.host if request.client else "unknown"
        return f"ip:{client_ip}"

    def _get_time_windows(self, current_time: float) -> Dict[str, float]:
        """Calculate time windows for different rate limits"""
        return {
            "minute": current_time - 60,
            "hour": current_time - 3600,
            "day": current_time - 86400
        }

    def _cleanup_old_entries(self, current_time: float):
        """Clean up old rate limit entries to prevent memory leaks"""
        if current_time - self.last_cleanup < 300:  # Only clean every 5 minutes
            return
        
        windows = self._get_time_windows(current_time)
        cutoff_time = windows["day"]  # Remove entries older than a day
        
        keys_to_remove = []
        for client_id, time_requests in self.requests.items():
            for window_name, request_times in time_requests.items():
                # Filter out old requests
                time_requests[window_name] = [t for t in request_times if t > cutoff_time]
            
            # Remove client if no recent requests
            if all(len(requests) == 0 for requests in time_requests.values()):
                keys_to_remove.append(client_id)
        
        for key in keys_to_remove:
            del self.requests[key]
        
        self.last_cleanup = current_time

    def _check_rate_limits(self, client_id: str, current_time: float) -> tuple[bool, str]:
        """Check if client has exceeded any rate limits"""
        windows = self._get_time_windows(current_time)
        
        if client_id not in self.requests:
            self.requests[client_id] = {
                "minute": [],
                "hour": [],
                "day": []
            }

        # Check different time windows
        for window_name, window_start in windows.items():
            # Clean old requests for this window
            self.requests[client_id][window_name] = [
                req_time for req_time in self.requests[client_id][window_name]
                if req_time > window_start
            ]
            
            # Check limits for this window
            if window_name == "minute" and len(self.requests[client_id][window_name]) >= self.requests_per_minute:
                return False, f"Rate limit exceeded: {self.requests_per_minute} requests per minute"
            elif window_name == "hour" and len(self.requests[client_id][window_name]) >= self.requests_per_hour:
                return False, f"Rate limit exceeded: {self.requests_per_hour} requests per hour"
            elif window_name == "day" and len(self.requests[client_id][window_name]) >= self.requests_per_day:
                return False, f"Rate limit exceeded: {self.requests_per_day} requests per day"

        return True, ""

    async def dispatch(self, request: Request, call_next):
        current_time = time.time()
        
        # Cleanup old entries periodically
        self._cleanup_old_entries(current_time)
        
        client_id = self._get_client_identifier(request)
        
        # Check rate limits
        allowed, limit_message = self._check_rate_limits(client_id, current_time)
        
        if not allowed:
            logger.warning(f"Rate limit exceeded for {client_id}: {limit_message}")
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail=limit_message,
                headers={
                    "Retry-After": "60",
                    "X-RateLimit-Limit": str(self.requests_per_minute),
                    "X-RateLimit-Remaining": "0",
                    "X-RateLimit-Reset": str(int(current_time + 60))
                }
            )

        # Record this request
        self.requests[client_id]["minute"].append(current_time)
        self.requests[client_id]["hour"].append(current_time)
        self.requests[client_id]["day"].append(current_time)

        response = await call_next(request)
        
        # Add rate limit headers to response
        remaining_minute = max(0, self.requests_per_minute - len(self.requests[client_id]["minute"]))
        remaining_hour = max(0, self.requests_per_hour - len(self.requests[client_id]["hour"]))
        remaining_day = max(0, self.requests_per_day - len(self.requests[client_id]["day"]))
        
        response.headers["X-RateLimit-Limit"] = f"{self.requests_per_minute}/{self.requests_per_hour}/{self.requests_per_day}"
        response.headers["X-RateLimit-Remaining"] = f"{remaining_minute}/{remaining_hour}/{remaining_day}"
        response.headers["X-RateLimit-Reset"] = str(int(current_time + 60))
        
        return response