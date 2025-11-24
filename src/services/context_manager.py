"""
Context Manager - Task 12
Palm Plantation Intelligence System

This module manages 1M+ token context for Llama 4 executive analysis,
handling prioritization, compression, and efficient loading.
"""

import asyncio
import time
from datetime import datetime
from typing import Dict, List, Optional, Any, Tuple, Union
from dataclasses import dataclass, asdict
from enum import Enum
import json
import re


class DataPriority(Enum):
    """Data priority levels for executives."""
    CRITICAL = "critical"  # KPIs, trends, strategic metrics
    HIGH = "high"  # Financial performance, operational metrics
    MEDIUM = "medium"  # Supporting data, detailed breakdowns
    LOW = "low"  # Raw data, minor details


class DataSource(Enum):
    """Data sources."""
    PRODUCTION_DB = "production_db"
    FINANCIAL_SYSTEM = "financial_system"
    MARKET_DATA = "market_data"
    WEATHER_API = "weather_api"
    HR_SYSTEM = "hr_system"
    SUPPLY_CHAIN = "supply_chain"
    QUALITY_SYSTEM = "quality_system"
    STRATEGIC_PLAN = "strategic_plan"
    BUDGET_SYSTEM = "budget_system"
    COMPETITOR_DATA = "competitor_data"


@dataclass
class DataChunk:
    """Data chunk for context management."""
    id: str
    source: str
    content: str
    priority: DataPriority
    token_count: int
    compression_ratio: float
    relevance_score: float
    created_at: datetime
    metadata: Dict[str, Any]

    def to_dict(self) -> Dict:
        result = asdict(self)
        result['created_at'] = self.created_at.isoformat()
        result['priority'] = self.priority.value
        return result


@dataclass
class ContextSegment:
    """Context segment for analysis."""
    segment_id: str
    title: str
    description: str
    chunks: List[DataChunk]
    total_tokens: int
    category: str
    executive_relevance: float

    def to_dict(self) -> Dict:
        result = asdict(self)
        result['chunks'] = [chunk.to_dict() for chunk in self.chunks]
        return result


@dataclass
class ExecutiveContext:
    """Complete executive context."""
    context_id: str
    title: str
    purpose: str
    segments: List[ContextSegment]
    total_tokens: int
    max_tokens: int
    compression_achieved: float
    created_at: datetime
    metadata: Dict[str, Any]

    def to_dict(self) -> Dict:
        result = asdict(self)
        result['created_at'] = self.created_at.isoformat()
        result['segments'] = [seg.to_dict() for seg in self.segments]
        return result

    @property
    def utilization_percentage(self) -> float:
        """Calculate token utilization percentage."""
        return (self.total_tokens / self.max_tokens) * 100

    @property
    def priority_distribution(self) -> Dict[str, int]:
        """Get distribution by priority."""
        distribution = {"critical": 0, "high": 0, "medium": 0, "low": 0}
        for segment in self.segments:
            for chunk in segment.chunks:
                distribution[chunk.priority.value] += 1
        return distribution


class ContextCompression:
    """Context compression for efficient storage."""

    def __init__(self, target_ratio: float = 0.3):
        """
        Initialize compression.

        Args:
            target_ratio: Target compression ratio (0.3 = 70% reduction)
        """
        self.target_ratio = target_ratio
        self.compression_stats = {
            "total_compressed": 0,
            "avg_ratio": 0.0,
            "time_saved": 0.0
        }

    async def compress(self, data: str, priority: DataPriority) -> Tuple[str, float]:
        """
        Compress data based on priority.

        Args:
            data: Data to compress
            priority: Data priority

        Returns:
            Tuple of (compressed_data, compression_ratio)
        """
        start_time = time.time()

        # Different compression strategies based on priority
        if priority == DataPriority.CRITICAL:
            # Minimal compression for critical data
            compressed = self._compress_minimal(data)
            ratio = 0.95
        elif priority == DataPriority.HIGH:
            # Moderate compression for high priority
            compressed = self._compress_moderate(data)
            ratio = 0.75
        elif priority == DataPriority.MEDIUM:
            # Standard compression for medium priority
            compressed = self._compress_standard(data)
            ratio = 0.50
        else:
            # Aggressive compression for low priority
            compressed = self._compress_aggressive(data)
            ratio = 0.30

        compression_time = time.time() - start_time
        self._update_stats(ratio, compression_time)

        return compressed, ratio

    def _compress_minimal(self, data: str) -> str:
        """Minimal compression - remove excessive whitespace."""
        # Remove extra whitespace but preserve formatting
        compressed = re.sub(r'[ \t]+', ' ', data)
        compressed = re.sub(r'\n\s*\n', '\n\n', compressed)
        return compressed.strip()

    def _compress_moderate(self, data: str) -> str:
        """Moderate compression - summarize sections."""
        lines = data.split('\n')
        compressed_lines = []
        skip_count = 0

        for line in lines:
            # Keep headers and important lines
            if (line.strip().startswith('#') or
                any(keyword in line.lower() for keyword in ['total', 'summary', 'key', 'important'])):
                if skip_count > 0:
                    compressed_lines.append(f"... ({skip_count} lines summarized)")
                    skip_count = 0
                compressed_lines.append(line.strip())
            elif skip_count < 5:
                skip_count += 1

        if skip_count > 0:
            compressed_lines.append(f"... ({skip_count} lines summarized)")

        return '\n'.join(compressed_lines)

    def _compress_standard(self, data: str) -> str:
        """Standard compression - extract key information."""
        # Keep first 20% and last 20%, compress middle
        lines = data.split('\n')
        total_lines = len(lines)

        if total_lines <= 10:
            return data

        keep_start = int(total_lines * 0.2)
        keep_end = int(total_lines * 0.8)

        start_part = '\n'.join(lines[:keep_start])
        end_part = '\n'.join(lines[keep_end:])
        middle_part = f"\n... [{keep_end - keep_start} lines summarized] ...\n"

        return start_part + middle_part + end_part

    def _compress_aggressive(self, data: str) -> str:
        """Aggressive compression - only summary points."""
        # Extract only summary, totals, and key metrics
        lines = data.split('\n')
        compressed_lines = ["EXTRACTED SUMMARY:"]
        added_count = 0

        for line in lines:
            if (any(keyword in line.lower() for keyword in
                    ['summary', 'total', 'overall', 'key', 'main', 'important']) and
                    added_count < 20):
                compressed_lines.append(line.strip())
                added_count += 1

        return '\n'.join(compressed_lines)

    def _update_stats(self, ratio: float, compression_time: float) -> None:
        """Update compression statistics."""
        self.compression_stats["total_compressed"] += 1

        total = self.compression_stats["total_compressed"]
        current_avg = self.compression_stats["avg_ratio"]
        self.compression_stats["avg_ratio"] = (current_avg * (total - 1) + ratio) / total
        self.compression_stats["time_saved"] += compression_time


class TokenCounter:
    """Token counting utility."""

    def __init__(self):
        self.stats = {
            "total_counted": 0,
            "avg_tokens_per_document": 0.0,
            "max_tokens_seen": 0
        }

    def count_tokens(self, text: str) -> int:
        """
        Count tokens in text.

        Args:
            text: Text to count

        Returns:
            Token count (approximation)
        """
        # Simple approximation: 1 token ≈ 4 characters
        token_count = max(1, len(text) // 4)

        # Update statistics
        self.stats["total_counted"] += 1
        self.stats["max_tokens_seen"] = max(self.stats["max_tokens_seen"], token_count)

        # Update average
        total = self.stats["total_counted"]
        current_avg = self.stats["avg_tokens_per_document"]
        self.stats["avg_tokens_per_document"] = (current_avg * (total - 1) + token_count) / total

        return token_count

    def estimate_tokens(self, data: Union[str, bytes, Dict[str, Any]]) -> int:
        """
        Estimate tokens for different data types.

        Args:
            data: Data to estimate

        Returns:
            Estimated token count
        """
        if isinstance(data, str):
            return self.count_tokens(data)
        elif isinstance(data, bytes):
            # Assume text content
            text = data.decode('utf-8', errors='ignore')
            return self.count_tokens(text)
        elif isinstance(data, dict):
            # JSON data - rough estimation
            json_str = json.dumps(data)
            return self.count_tokens(json_str)
        else:
            return 0

    def get_statistics(self) -> Dict[str, Any]:
        """Get token counting statistics."""
        return {
            "documents_counted": self.stats["total_counted"],
            "avg_tokens_per_document": round(self.stats["avg_tokens_per_document"], 0),
            "max_tokens_seen": self.stats["max_tokens_seen"]
        }


class ContextManager:
    """
    Manager for 1M+ token context.

    Features:
    - Prioritize data for executives
    - Compress based on priority
    - Efficient context loading
    - Token utilization tracking
    """

    def __init__(self, max_tokens: int = 1048576):
        """
        Initialize context manager.

        Args:
            max_tokens: Maximum token limit (default: 1M)
        """
        self.max_tokens = max_tokens
        self.token_counter = TokenCounter()
        self.compression = ContextCompression()
        self.contexts: Dict[str, ExecutiveContext] = {}
        self.usage_stats = {
            "contexts_created": 0,
            "total_tokens_processed": 0,
            "avg_compression_ratio": 0.0,
            "efficiency_score": 0.0
        }

    async def load_context(
        self,
        data_sources: List[Dict[str, Any]],
        purpose: str,
        title: str
    ) -> ExecutiveContext:
        """
        Load context from multiple data sources.

        Args:
            data_sources: List of data sources with content
            purpose: Purpose of the analysis
            title: Title for the context

        Returns:
            ExecutiveContext with loaded data
        """
        start_time = time.time()

        # Create context ID
        context_id = f"ctx_{int(time.time())}_{len(self.contexts)}"

        # Extract and prioritize data
        chunks = await self._extract_and_prioritize(data_sources)

        # Compress chunks
        compressed_chunks = await self._compress_chunks(chunks)

        # Create segments
        segments = self._create_segments(compressed_chunks)

        # Build executive context
        context = ExecutiveContext(
            context_id=context_id,
            title=title,
            purpose=purpose,
            segments=segments,
            total_tokens=sum(seg.total_tokens for seg in segments),
            max_tokens=self.max_tokens,
            compression_achieved=self._calculate_compression_ratio(chunks, compressed_chunks),
            created_at=datetime.now(),
            metadata={
                "loading_time": time.time() - start_time,
                "source_count": len(data_sources),
                "chunk_count": len(compressed_chunks)
            }
        )

        # Store context
        self.contexts[context_id] = context
        self.usage_stats["contexts_created"] += 1
        self.usage_stats["total_tokens_processed"] += context.total_tokens

        return context

    async def _extract_and_prioritize(self, data_sources: List[Dict[str, Any]]) -> List[DataChunk]:
        """Extract data and assign priorities."""
        chunks = []

        for i, source in enumerate(data_sources):
            source_name = source.get('name', f'source_{i}')
            content = source.get('content', '')
            source_type = source.get('type', 'unknown')

            # Assign priority based on executive importance
            priority = self._determine_priority(source_type)

            # Estimate tokens
            token_count = self.token_counter.estimate_tokens(content)

            chunk = DataChunk(
                id=f"chunk_{i}_{source_name}",
                source=source_name,
                content=content,
                priority=priority,
                token_count=token_count,
                compression_ratio=1.0,
                relevance_score=self._calculate_relevance(content, priority),
                created_at=datetime.now(),
                metadata={
                    "type": source_type,
                    "raw_size": len(content),
                    "executive_importance": self._get_executive_importance(source_type)
                }
            )
            chunks.append(chunk)

        return chunks

    def _determine_priority(self, source_type: str) -> DataPriority:
        """Determine priority based on source type."""
        priority_map = {
            "production_db": DataPriority.CRITICAL,
            "financial_system": DataPriority.CRITICAL,
            "market_data": DataPriority.HIGH,
            "strategic_plan": DataPriority.HIGH,
            "budget_system": DataPriority.HIGH,
            "weather_api": DataPriority.MEDIUM,
            "hr_system": DataPriority.MEDIUM,
            "supply_chain": DataPriority.MEDIUM,
            "competitor_data": DataPriority.LOW,
            "quality_system": DataPriority.LOW
        }

        return priority_map.get(source_type, DataPriority.MEDIUM)

    def _calculate_relevance(self, content: str, priority: DataPriority) -> float:
        """Calculate relevance score for content."""
        # Base score from priority
        base_scores = {
            DataPriority.CRITICAL: 0.9,
            DataPriority.HIGH: 0.7,
            DataPriority.MEDIUM: 0.5,
            DataPriority.LOW: 0.3
        }

        base_score = base_scores.get(priority, 0.5)

        # Adjust based on content indicators
        indicators = ['total', 'summary', 'key', 'important', 'executive', 'kpi']
        indicator_count = sum(1 for indicator in indicators if indicator in content.lower())

        # Add bonus for executive-relevant terms
        relevance_boost = min(0.1, indicator_count * 0.02)

        return min(1.0, base_score + relevance_boost)

    def _get_executive_importance(self, source_type: str) -> str:
        """Get executive importance level."""
        importance_map = {
            "production_db": "Critical for operational decisions",
            "financial_system": "Critical for financial oversight",
            "market_data": "High - market positioning",
            "strategic_plan": "High - strategic direction",
            "budget_system": "High - financial planning",
            "weather_api": "Medium - operational impact",
            "hr_system": "Medium - workforce planning",
            "supply_chain": "Medium - procurement strategy",
            "competitor_data": "Low - competitive intelligence",
            "quality_system": "Low - quality oversight"
        }
        return importance_map.get(source_type, "Unknown importance")

    async def _compress_chunks(self, chunks: List[DataChunk]) -> List[DataChunk]:
        """Compress chunks based on priority."""
        compressed_chunks = []

        for chunk in chunks:
            # Compress based on priority
            compressed_content, compression_ratio = await self.compression.compress(
                chunk.content,
                chunk.priority
            )

            # Recalculate token count
            new_token_count = self.token_counter.count_tokens(compressed_content)

            # Create compressed chunk
            compressed_chunk = DataChunk(
                id=chunk.id,
                source=chunk.source,
                content=compressed_content,
                priority=chunk.priority,
                token_count=new_token_count,
                compression_ratio=compression_ratio,
                relevance_score=chunk.relevance_score,
                created_at=chunk.created_at,
                metadata={**chunk.metadata, "compressed": True}
            )

            compressed_chunks.append(compressed_chunk)

        return compressed_chunks

    def _create_segments(self, chunks: List[DataChunk]) -> List[ContextSegment]:
        """Create context segments."""
        segments_by_category = {}
        segment_id_counter = 0

        # Group chunks by category
        for chunk in chunks:
            category = chunk.priority.value

            if category not in segments_by_category:
                segments_by_category[category] = []

            segments_by_category[category].append(chunk)

        # Create segments
        segments = []
        for category, category_chunks in segments_by_category.items():
            segment_id = f"segment_{segment_id_counter}"
            segment_id_counter += 1

            segment = ContextSegment(
                segment_id=segment_id,
                title=f"{category.replace('_', ' ').title()} Data",
                description=f"Executive {category} priority data and metrics",
                chunks=category_chunks,
                total_tokens=sum(chunk.token_count for chunk in category_chunks),
                category=category,
                executive_relevance=self._calculate_segment_relevance(category_chunks)
            )
            segments.append(segment)

        return segments

    def _calculate_segment_relevance(self, chunks: List[DataChunk]) -> float:
        """Calculate executive relevance of segment."""
        if not chunks:
            return 0.0

        avg_relevance = sum(chunk.relevance_score for chunk in chunks) / len(chunks)
        return round(avg_relevance, 2)

    def _calculate_compression_ratio(
        self,
        original_chunks: List[DataChunk],
        compressed_chunks: List[DataChunk]
    ) -> float:
        """Calculate overall compression ratio."""
        original_tokens = sum(chunk.token_count for chunk in original_chunks)
        compressed_tokens = sum(chunk.token_count for chunk in compressed_chunks)

        if original_tokens == 0:
            return 1.0

        return round(compressed_tokens / original_tokens, 3)

    def get_context(self, context_id: str) -> Optional[ExecutiveContext]:
        """Get context by ID."""
        return self.contexts.get(context_id)

    def list_contexts(self) -> List[ExecutiveContext]:
        """List all contexts."""
        return list(self.contexts.values())

    def delete_context(self, context_id: str) -> bool:
        """Delete context by ID."""
        if context_id in self.contexts:
            del self.contexts[context_id]
            return True
        return False

    def get_statistics(self) -> Dict[str, Any]:
        """Get context manager statistics."""
        # Calculate efficiency score
        contexts_count = self.usage_stats["contexts_created"]
        if contexts_count > 0:
            avg_utilization = sum(
                ctx.utilization_percentage for ctx in self.contexts.values()
            ) / contexts_count
            self.usage_stats["efficiency_score"] = avg_utilization
        else:
            self.usage_stats["efficiency_score"] = 0.0

        return {
            "status": "success",
            "statistics": {
                "contexts_created": self.usage_stats["contexts_created"],
                "total_tokens_processed": self.usage_stats["total_tokens_processed"],
                "avg_tokens_per_context": round(
                    self.usage_stats["total_tokens_processed"] /
                    max(1, self.usage_stats["contexts_created"])
                ),
                "efficiency_score": round(self.usage_stats["efficiency_score"], 2),
                "contexts_stored": len(self.contexts)
            },
            "configuration": {
                "max_tokens": self.max_tokens,
                "compression_enabled": True,
                "priority_levels": 4
            },
            "token_counting": self.token_counter.get_statistics(),
            "compression": {
                "total_compressed": self.compression.compression_stats["total_compressed"],
                "avg_compression_ratio": round(
                    self.compression.compression_stats["avg_ratio"], 3
                ),
                "time_saved": round(
                    self.compression.compression_stats["time_saved"], 3
                )
            }
        }

    def clear_contexts(self) -> None:
        """Clear all contexts."""
        self.contexts.clear()
        self.usage_stats = {
            "contexts_created": 0,
            "total_tokens_processed": 0,
            "avg_compression_ratio": 0.0,
            "efficiency_score": 0.0
        }

    def get_token_utilization(self) -> Dict[str, float]:
        """Get token utilization statistics."""
        if not self.contexts:
            return {}

        utilizations = {}
        for context_id, context in self.contexts.items():
            utilizations[context_id] = {
                "total_tokens": context.total_tokens,
                "utilization_pct": context.utilization_percentage,
                "efficiency": context.compression_achieved
            }

        return utilizations

    def optimize_for_executives(
        self,
        data_sources: List[Dict[str, Any]],
        executive_focus: str = "strategic_decisions"
    ) -> Dict[str, Any]:
        """
        Optimize data prioritization for executives.

        Args:
            data_sources: Data sources to optimize
            executive_focus: Executive focus area

        Returns:
            Optimization recommendations
        """
        recommendations = {
            "focus_area": executive_focus,
            "priority_adjustments": [],
            "compression_suggestions": [],
            "token_allocation": {}
        }

        # Analyze data for executive focus
        for source in data_sources:
            source_type = source.get('type', 'unknown')
            content = source.get('content', '')

            # Adjust priorities based on focus
            if executive_focus == "strategic_decisions":
                if source_type in ['market_data', 'strategic_plan', 'competitor_data']:
                    recommendations["priority_adjustments"].append({
                        "source": source_type,
                        "current_priority": self._determine_priority(source_type).value,
                        "suggested_priority": "high",
                        "reason": "Critical for strategic decisions"
                    })
            elif executive_focus == "operational_efficiency":
                if source_type in ['production_db', 'quality_system', 'hr_system']:
                    recommendations["priority_adjustments"].append({
                        "source": source_type,
                        "current_priority": self._determine_priority(source_type).value,
                        "suggested_priority": "critical",
                        "reason": "Core operational metrics"
                    })

        # Token allocation suggestions
        recommendations["token_allocation"] = {
            "critical_data": "40% (400K tokens)",
            "high_priority": "25% (250K tokens)",
            "medium_priority": "20% (200K tokens)",
            "supporting_details": "15% (150K tokens)"
        }

        return recommendations
