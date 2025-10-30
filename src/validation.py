from pydantic import BaseModel, validator
from typing import Optional
import re

class QueryRequest(BaseModel):
    natural_language_query: str

    @validator('natural_language_query')
    def validate_query_length(cls, v):
        if len(v.strip()) < 3:
            raise ValueError('Query must be at least 3 characters long')
        if len(v) > 1000:
            raise ValueError('Query must not exceed 1000 characters')
        return v.strip()

    @validator('natural_language_query')
    def validate_query_content(cls, v):
        # Comprehensive SQL injection prevention
        dangerous_patterns = [
            # SQL keywords commonly used in attacks
            r'(union\s+select|exec\s*\(|execute\s*\(|drop\s+\w+|create\s+\w+|alter\s+\w+|delete\s+from|insert\s+into)',
            # Comment sequences
            r'(/\*.*\*/|--[\s\r\n]*\w|#[^\n]*\n)',
            # String manipulation functions
            r'(char\s*\(|ascii\s*\(|hex\s*\(|substring\s*\(|replace\s*\()',
            # Conditional statements that could be used for time-based attacks
            r'(waitfor\s+delay|benchmark\s*\(|sleep\s*\()',
            # Common SQL injection patterns
            r'(or\s+1\s*=\s*1|and\s+1\s*=\s*1)',
            # Concatenation attempts
            r'(\|\||\+)',
            # Potential attempts to bypass filters
            r'(having|group\s+by|order\s+by|limit)',
        ]
        
        # AI prompt injection prevention
        ai_dangerous_patterns = [
            # Prompt injection patterns
            r'(ignore\s+previous\s+instructions|forget\s+all\s+previous|system\s+prompt)',
            # Role-playing attempts to override instructions
            r'(you\s+are\s+now\s+[a-z]+|pretend\s+to\s+be|act\s+as\s+if)',
            # Instruction override attempts
            r'(new\s+instructions|override\s+settings|different\s+role)',
            # Data exfiltration attempts
            r'(show\s+me\s+your\s+prompt|reveal\s+your\s+instructions)',
            # Jailbreaking attempts
            r'(jailbreak|bypass\s+restrictions|circumvent\s+safety)',
            # Code execution attempts
            r'(import\s+os|exec\s*\(|eval\s*\(|__import__)',
            # System access attempts
            r'(system\s+call|shell\s+command|\$\()',
        ]
        
        all_dangerous_patterns = dangerous_patterns + ai_dangerous_patterns
        
        for pattern in all_dangerous_patterns:
            if re.search(pattern, v, re.IGNORECASE):
                raise ValueError('Query contains potentially dangerous content')
        return v

class AnalyticsRequest(BaseModel):
    query_id: int
    analysis_type: str = "basic"

    @validator('query_id')
    def validate_query_id(cls, v):
        if v <= 0:
            raise ValueError('Query ID must be a positive integer')
        return v

    @validator('analysis_type')
    def validate_analysis_type(cls, v):
        valid_types = ['basic', 'correlation', 'distribution', 'trends']
        if v not in valid_types:
            raise ValueError(f'Analysis type must be one of: {", ".join(valid_types)}')
        return v

class PaginationParams(BaseModel):
    page: int = 1
    per_page: int = 50

    @validator('page')
    def validate_page(cls, v):
        if v < 1:
            raise ValueError('Page must be greater than 0')
        return v

    @validator('per_page')
    def validate_per_page(cls, v):
        if v < 1 or v > 100:
            raise ValueError('Per page must be between 1 and 100')
        return v