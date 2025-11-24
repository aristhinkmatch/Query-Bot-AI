"""
Voice Query Classifier - Task 13
Palm Plantation Intelligence System

This module classifies voice queries to determine intent, complexity,
and optimal routing for multilingual plantation queries.
"""

import asyncio
import time
from datetime import datetime
from typing import Dict, List, Optional, Any, Tuple
from dataclasses import dataclass, asdict
from enum import Enum
import re


class QueryIntent(Enum):
    """Query intent categories."""
    PRODUCTION_INQUIRY = "production_inquiry"
    BUDGET_CHECK = "budget_check"
    YIELD_ANALYSIS = "yield_analysis"
    SUPPLY_CHAIN = "supply_chain"
    WEATHER_IMPACT = "weather_impact"
    HR_PRODUCTIVITY = "hr_productivity"
    MAINTENANCE = "maintenance"
    QUALITY_CHECK = "quality_check"
    GENERAL_QUESTION = "general_question"
    EMERGENCY = "emergency"


class QueryDomain(Enum):
    """Query domain categories."""
    TBS_PRODUCTION = "tbs_production"
    CPO_YIELD = "cpo_yield"
    PK_YIELD = "pk_yield"
    BUDGET_VARIANCE = "budget_variance"
    EFFICIENCY = "efficiency"
    HARVESTING = "harvesting"
    MILLING = "milling"
    WEATHER = "weather"
    HR = "human_resources"
    QUALITY_CONTROL = "quality_control"
    UNKNOWN = "unknown"


@dataclass
class IntentPattern:
    """Intent pattern definition."""
    intent: QueryIntent
    keywords: List[str]
    patterns: List[str]
    examples: List[str]
    priority: int
    confidence_threshold: float

    def to_dict(self) -> Dict:
        result = asdict(self)
        result['intent'] = self.intent.value
        return result


@dataclass
class ClassificationResult:
    """Query classification result."""
    query_id: str
    original_text: str
    intent: QueryIntent
    domain: QueryDomain
    complexity: str
    confidence: float
    keywords: List[str]
    language: str
    time_reference: Optional[str]
    action_required: str
    metadata: Dict[str, Any]

    def to_dict(self) -> Dict:
        result = asdict(self)
        result['intent'] = self.intent.value
        result['domain'] = self.domain.value
        return result


class VoiceQueryClassifier:
    """
    Classifier for voice queries from plantation workers.

    Features:
    - Intent detection
    - Domain classification
    - Complexity assessment
    - Language identification
    - Time reference extraction
    """

    def __init__(self):
        """Initialize voice query classifier."""
        self.intent_patterns = self._load_intent_patterns()
        self.domain_keywords = self._load_domain_keywords()
        self.classification_history = []
        self.statistics = {
            "total_classified": 0,
            "intent_distribution": {},
            "domain_distribution": {},
            "avg_confidence": 0.0,
            "complexity_distribution": {},
            "language_distribution": {}
        }

    def _load_intent_patterns(self) -> List[IntentPattern]:
        """Load intent classification patterns."""
        patterns = []

        # Production Inquiry
        patterns.append(IntentPattern(
            intent=QueryIntent.PRODUCTION_INQUIRY,
            keywords=["tbs", "hasil", "produksi", "tampilkan", "show", "cek"],
            patterns=[r"tampilkan\s+\w+", r"show\s+\w+", r"cek\s+\w+", r"hasil\s+\w+"],
            examples=[
                "tampilkan TBS kemarin",
                "show today's production",
                "cek produksi CPO minggu ini"
            ],
            priority=1,
            confidence_threshold=0.8
        ))

        # Budget Check
        patterns.append(IntentPattern(
            intent=QueryIntent.BUDGET_CHECK,
            keywords=["budget", "anggaran", "vs", "selisih", "actual"],
            patterns=[r"budget\s+vs\s+", r"anggaran\s+", r"selisih\s+anggaran"],
            examples=[
                "cek budget vs actual",
                "selisih anggaran bulan ini",
                "budget achievement hari ini"
            ],
            priority=1,
            confidence_threshold=0.85
        ))

        # Yield Analysis
        patterns.append(IntentPattern(
            intent=QueryIntent.YIELD_ANALYSIS,
            keywords=["yield", "efisiensi", "cpo", "pk", "extraction"],
            patterns=[r"cek\s+yield", r"efisiensi\s+", r"\w+\s+yield"],
            examples=[
                "cek yield CPO hari ini",
                "efisiensi ekstraksi",
                "show palm kernel yield"
            ],
            priority=1,
            confidence_threshold=0.85
        ))

        # Supply Chain
        patterns.append(IntentPattern(
            intent=QueryIntent.SUPPLY_CHAIN,
            keywords=["delivery", "pengiriman", "supplier", "stock", "inventory"],
            patterns=[r"stock\s+", r"pengiriman\s+", r"delivery\s+"],
            examples=[
                "cek stock hari ini",
                "delivery status",
                "pengiriman TBS"
            ],
            priority=2,
            confidence_threshold=0.75
        ))

        # Weather Impact
        patterns.append(IntentPattern(
            intent=QueryIntent.WEATHER_IMPACT,
            keywords=["cuaca", "weather", "hujan", "rain", "kering", "dry"],
            patterns=[r"cuaca\s+", r"weather\s+", r"impact\s+weather"],
            examples=[
                "cek cuaca",
                "weather impact on production",
                "hujan affect TBS"
            ],
            priority=2,
            confidence_threshold=0.70
        ))

        # HR Productivity
        patterns.append(IntentPattern(
            intent=QueryIntent.HR_PRODUCTIVITY,
            keywords=["worker", "karyawan", "productivity", "produktivitas", "team"],
            patterns=[r"\w+\s+productivity", r"produktivitas\s+"],
            examples=[
                "cek worker productivity",
                "team performance",
                "produktivitas hari ini"
            ],
            priority=3,
            confidence_threshold=0.70
        ))

        # Quality Check
        patterns.append(IntentPattern(
            intent=QueryIntent.QUALITY_CHECK,
            keywords=["quality", "kualitas", "grade", "mutu"],
            patterns=[r"cek\s+quality", r"kualitas\s+", r"\w+\s+grade"],
            examples=[
                "cek quality CPO",
                "kualitas TBS",
                "show quality grade"
            ],
            priority=2,
            confidence_threshold=0.75
        ))

        # General Question
        patterns.append(IntentPattern(
            intent=QueryIntent.GENERAL_QUESTION,
            keywords=["apa", "what", "bagaimana", "how", "kenapa", "why"],
            patterns=[r"apa\s+", r"what\s+", r"bagaimana\s+", r"how\s+"],
            examples=[
                "apa status today",
                "what is the yield",
                "how is production"
            ],
            priority=3,
            confidence_threshold=0.60
        ))

        return patterns

    def _load_domain_keywords(self) -> Dict[QueryDomain, List[str]]:
        """Load domain-specific keywords."""
        return {
            QueryDomain.TBS_PRODUCTION: [
                "tbs", "tandan buah", "ffb", "fresh fruit bunches",
                "panen", "harvest"
            ],
            QueryDomain.CPO_YIELD: [
                "cpo", "crude palm oil", "minyak kelapa",
                "yield", "extraction"
            ],
            QueryDomain.PK_YIELD: [
                "pk", "palm kernel", "biji kelapa",
                "kernel yield"
            ],
            QueryDomain.BUDGET_VARIANCE: [
                "budget", "anggaran", "vs", "variance", "actual",
                "selisih", "anggaran"
            ],
            QueryDomain.EFFICIENCY: [
                "efisiensi", "efficiency", "performance",
                "performansi"
            ],
            QueryDomain.HARVESTING: [
                "panen", "harvest", "pemangkasan",
                "harvesting"
            ],
            QueryDomain.MILLING: [
                "mill", "pabrik", "milling", "processing"
            ],
            QueryDomain.WEATHER: [
                "cuaca", "weather", "hujan", "rain",
                "kering", "dry", "angin", "wind"
            ],
            QueryDomain.HR: [
                "karyawan", "worker", "employee",
                "productivity", "team", "crew"
            ],
            QueryDomain.QUALITY_CONTROL: [
                "quality", "kualitas", "grade", "mutu",
                "standar", "standard"
            ]
        }

    async def classify_query(
        self,
        query: str,
        language: Optional[str] = None,
        enhanced_query: Optional[str] = None
    ) -> ClassificationResult:
        """
        Classify voice query.

        Args:
            query: Original query text
            language: Optional language hint
            enhanced_query: Optional enhanced query with vocabulary

        Returns:
            ClassificationResult with intent and domain
        """
        start_time = time.time()

        try:
            query_to_classify = enhanced_query if enhanced_query else query

            # Detect language if not provided
            if language is None:
                language = await self._detect_language(query_to_classify)

            # Extract keywords
            keywords = await self._extract_keywords(query_to_classify)

            # Detect intent
            intent = await self._detect_intent(query_to_classify, keywords)

            # Detect domain
            domain = await self._detect_domain(query_to_classify, keywords)

            # Assess complexity
            complexity = await self._assess_complexity(query_to_classify, keywords)

            # Extract time reference
            time_reference = await self._extract_time_reference(query_to_classify)

            # Determine action required
            action_required = await self._determine_action(intent, domain)

            # Calculate confidence
            confidence = self._calculate_confidence(intent, keywords, language)

            # Generate query ID
            query_id = f"q_{int(time.time())}_{hash(query) % 10000}"

            result = ClassificationResult(
                query_id=query_id,
                original_text=query,
                intent=intent,
                domain=domain,
                complexity=complexity,
                confidence=confidence,
                keywords=keywords,
                language=language,
                time_reference=time_reference,
                action_required=action_required,
                metadata={
                    "processing_time": time.time() - start_time,
                    "enhanced_query": enhanced_query,
                    "intent_patterns_matched": len(keywords),
                    "timestamp": datetime.now().isoformat()
                }
            )

            # Update statistics
            self._update_statistics(result)

            return result

        except Exception as e:
            # Return generic classification on error
            return ClassificationResult(
                query_id=f"q_{int(time.time())}_error",
                original_text=query,
                intent=QueryIntent.GENERAL_QUESTION,
                domain=QueryDomain.UNKNOWN,
                complexity="unknown",
                confidence=0.0,
                keywords=[],
                language=language or "unknown",
                time_reference=None,
                action_required="manual_review",
                metadata={
                    "error": str(e),
                    "processing_time": time.time() - start_time
                }
            )

    async def _detect_language(self, query: str) -> str:
        """Detect query language."""
        indonesian_indicators = {
            "tampilkan", "cek", "hasil", "kemarin", "hari ini",
            "panen", "budget", "vs", "cuaca", "efisiensi"
        }
        english_indicators = {
            "show", "check", "output", "yesterday", "today",
            "harvest", "budget", "versus", "weather", "efficiency"
        }

        query_lower = query.lower()
        id_score = sum(1 for word in indonesian_indicators if word in query_lower)
        en_score = sum(1 for word in english_indicators if word in query_lower)

        if id_score > 0 and en_score > 0:
            return "mixed"
        elif id_score > en_score:
            return "id"
        else:
            return "en"

    async def _extract_keywords(self, query: str) -> List[str]:
        """Extract keywords from query."""
        # Normalize query
        query_lower = query.lower()

        # Find all vocabulary terms and keywords
        keywords = []

        # Check for known keywords
        for domain, domain_keywords in self.domain_keywords.items():
            for keyword in domain_keywords:
                if keyword.lower() in query_lower:
                    keywords.append(keyword)

        # Add action keywords
        action_keywords = ["tampilkan", "show", "cek", "check", "apa", "what"]
        for keyword in action_keywords:
            if keyword in query_lower:
                keywords.append(keyword)

        # Add time references
        time_refs = ["kemarin", "yesterday", "hari ini", "today", "minggu", "week"]
        for ref in time_refs:
            if ref in query_lower:
                keywords.append(ref)

        # Remove duplicates while preserving order
        seen = set()
        unique_keywords = [k for k in keywords if not (k in seen or seen.add(k))]

        return unique_keywords

    async def _detect_intent(
        self,
        query: str,
        keywords: List[str]
    ) -> QueryIntent:
        """Detect query intent."""
        best_intent = QueryIntent.GENERAL_QUESTION
        best_score = 0.0

        for pattern in self.intent_patterns:
            score = 0.0

            # Keyword match
            keyword_matches = sum(1 for keyword in keywords if keyword in pattern.keywords)
            if keyword_matches > 0:
                score += keyword_matches / len(pattern.keywords) * 0.6

            # Pattern match
            for pattern_str in pattern.patterns:
                if re.search(pattern_str, query, re.IGNORECASE):
                    score += 0.4
                    break

            # Example similarity (simplified)
            for example in pattern.examples:
                if self._calculate_similarity(query, example) > 0.5:
                    score += 0.2

            # Normalize score
            score = min(1.0, score)

            if score > best_score:
                best_score = score
                best_intent = pattern.intent

        return best_intent

    def _calculate_similarity(self, text1: str, text2: str) -> float:
        """Calculate text similarity (simplified)."""
        words1 = set(text1.lower().split())
        words2 = set(text2.lower().split())

        if not words1 and not words2:
            return 1.0
        if not words1 or not words2:
            return 0.0

        intersection = words1.intersection(words2)
        union = words1.union(words2)

        return len(intersection) / len(union)

    async def _detect_domain(
        self,
        query: str,
        keywords: List[str]
    ) -> QueryDomain:
        """Detect query domain."""
        domain_scores = {}

        for domain, domain_keywords in self.domain_keywords.items():
            score = sum(1 for keyword in keywords if keyword in domain_keywords)
            if score > 0:
                domain_scores[domain] = score

        if not domain_scores:
            return QueryDomain.UNKNOWN

        # Return domain with highest score
        best_domain = max(domain_scores.items(), key=lambda x: x[1])[0]
        return best_domain

    async def _assess_complexity(
        self,
        query: str,
        keywords: List[str]
    ) -> str:
        """Assess query complexity."""
        # Simple heuristic for complexity
        word_count = len(query.split())
        keyword_count = len(keywords)

        # Time references add complexity
        time_refs = ["kemarin", "yesterday", "hari ini", "today", "minggu", "week", "bulan", "month"]
        has_time_ref = any(ref in query.lower() for ref in time_refs)

        # Comparison operators add complexity
        comparisons = ["vs", "versus", "dibandingkan", "compared"]
        has_comparison = any(comp in query.lower() for comp in comparisons)

        # Calculate complexity score
        complexity_score = 0

        if word_count <= 5:
            complexity_score += 1
        elif word_count <= 10:
            complexity_score += 2
        else:
            complexity_score += 3

        if keyword_count >= 3:
            complexity_score += 1

        if has_time_ref:
            complexity_score += 1

        if has_comparison:
            complexity_score += 1

        # Map to complexity levels
        if complexity_score <= 2:
            return "simple"
        elif complexity_score <= 4:
            return "moderate"
        else:
            return "complex"

    async def _extract_time_reference(self, query: str) -> Optional[str]:
        """Extract time reference from query."""
        time_refs = {
            "kemarin": "yesterday",
            "yesterday": "yesterday",
            "hari ini": "today",
            "today": "today",
            "minggu ini": "this week",
            "this week": "this week",
            "bulan ini": "this month",
            "this month": "this month"
        }

        query_lower = query.lower()
        for ref, normalized in time_refs.items():
            if ref in query_lower:
                return normalized

        return None

    async def _determine_action(self, intent: QueryIntent, domain: QueryDomain) -> str:
        """Determine required action based on intent and domain."""
        action_map = {
            QueryIntent.PRODUCTION_INQUIRY: "display_data",
            QueryIntent.BUDGET_CHECK: "calculate_variance",
            QueryIntent.YIELD_ANALYSIS: "analyze_metrics",
            QueryIntent.SUPPLY_CHAIN: "check_status",
            QueryIntent.WEATHER_IMPACT: "analyze_correlation",
            QueryIntent.HR_PRODUCTIVITY: "generate_report",
            QueryIntent.QUALITY_CHECK: "retrieve_metrics",
            QueryIntent.GENERAL_QUESTION: "provide_answer",
            QueryIntent.EMERGENCY: "escalate"
        }

        return action_map.get(intent, "unknown_action")

    def _calculate_confidence(
        self,
        intent: QueryIntent,
        keywords: List[str],
        language: str
    ) -> float:
        """Calculate classification confidence."""
        # Base confidence from pattern matching
        pattern = next(
            (p for p in self.intent_patterns if p.intent == intent),
            None
        )

        base_confidence = pattern.confidence_threshold if pattern else 0.5

        # Adjust based on keyword count
        keyword_bonus = min(len(keywords) * 0.05, 0.20)

        # Adjust based on language clarity
        language_bonus = 0.1 if language in ["id", "en"] else 0.05

        confidence = base_confidence + keyword_bonus + language_bonus

        return min(1.0, confidence)

    def _update_statistics(self, result: ClassificationResult) -> None:
        """Update classification statistics."""
        self.statistics["total_classified"] += 1

        # Update intent distribution
        intent_str = result.intent.value
        self.statistics["intent_distribution"][intent_str] = \
            self.statistics["intent_distribution"].get(intent_str, 0) + 1

        # Update domain distribution
        domain_str = result.domain.value
        self.statistics["domain_distribution"][domain_str] = \
            self.statistics["domain_distribution"].get(domain_str, 0) + 1

        # Update complexity distribution
        complexity = result.complexity
        self.statistics["complexity_distribution"][complexity] = \
            self.statistics["complexity_distribution"].get(complexity, 0) + 1

        # Update language distribution
        language = result.language
        self.statistics["language_distribution"][language] = \
            self.statistics["language_distribution"].get(language, 0) + 1

        # Update average confidence
        total = self.statistics["total_classified"]
        current_avg = self.statistics["avg_confidence"]
        self.statistics["avg_confidence"] = (
            (current_avg * (total - 1) + result.confidence) / total
        )

    async def batch_classify(
        self,
        queries: List[str],
        languages: Optional[List[str]] = None
    ) -> List[ClassificationResult]:
        """
        Classify multiple queries in batch.

        Args:
            queries: List of queries
            languages: Optional list of language hints

        Returns:
            List of ClassificationResult
        """
        tasks = []
        for i, query in enumerate(queries):
            language = languages[i] if languages and i < len(languages) else None
            task = self.classify_query(query, language)
            tasks.append(task)

        results = await asyncio.gather(*tasks, return_exceptions=True)

        # Convert exceptions to error results
        final_results = []
        for i, result in enumerate(results):
            if isinstance(result, Exception):
                error_result = ClassificationResult(
                    query_id=f"q_{int(time.time())}_error_{i}",
                    original_text=queries[i],
                    intent=QueryIntent.GENERAL_QUESTION,
                    domain=QueryDomain.UNKNOWN,
                    complexity="unknown",
                    confidence=0.0,
                    keywords=[],
                    language=languages[i] if languages and i < len(languages) else "unknown",
                    time_reference=None,
                    action_required="manual_review",
                    metadata={
                        "error": str(result),
                        "query_index": i
                    }
                )
                final_results.append(error_result)
            else:
                final_results.append(result)

        return final_results

    def get_classification_statistics(self) -> Dict[str, Any]:
        """Get classification statistics."""
        return {
            "status": "success",
            "statistics": {
                "total_classified": self.statistics["total_classified"],
                "avg_confidence": round(self.statistics["avg_confidence"], 3)
            },
            "intent_distribution": self.statistics["intent_distribution"],
            "domain_distribution": self.statistics["domain_distribution"],
            "complexity_distribution": self.statistics["complexity_distribution"],
            "language_distribution": self.statistics["language_distribution"],
            "capabilities": {
                "supported_intents": [i.value for i in QueryIntent],
                "supported_domains": [d.value for d in QueryDomain],
                "supported_languages": ["id", "en", "mixed"],
                "features": [
                    "intent_detection",
                    "domain_classification",
                    "complexity_assessment",
                    "time_reference_extraction",
                    "multilingual_support",
                    "batch_processing"
                ]
            }
        }

    def get_intent_patterns(self) -> List[Dict[str, Any]]:
        """Get intent classification patterns."""
        return [pattern.to_dict() for pattern in self.intent_patterns]

    def clear_history(self) -> None:
        """Clear classification history."""
        self.classification_history.clear()
        self.statistics = {
            "total_classified": 0,
            "intent_distribution": {},
            "domain_distribution": {},
            "avg_confidence": 0.0,
            "complexity_distribution": {},
            "language_distribution": {}
        }
