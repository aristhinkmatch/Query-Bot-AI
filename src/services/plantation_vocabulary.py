"""
Plantation Vocabulary - Task 13
Palm Plantation Intelligence System

This module manages plantation-specific terminology for voice queries,
enhancing transcription accuracy and query understanding.
"""

import asyncio
import time
from datetime import datetime
from typing import Dict, List, Optional, Any, Set, Tuple
from dataclasses import dataclass, asdict
from enum import Enum
import re


class TermCategory(Enum):
    """Term category types."""
    PRODUCTION = "production"
    QUALITY = "quality"
    BUDGET = "budget"
    HARVESTING = "harvesting"
    MILLING = "milling"
    LOGISTICS = "logistics"
    WEATHER = "weather"
    HR = "human_resources"
    MAINTENANCE = "maintenance"
    ENVIRONMENTAL = "environmental"


@dataclass
class VocabularyTerm:
    """Vocabulary term definition."""
    term: str
    category: TermCategory
    full_definition: str
    synonyms: List[str]
    abbreviations: List[str]
    indonesian_translation: Optional[str]
    english_translation: Optional[str]
    usage_examples: List[str]
    confidence_weight: float  # 0-1, higher = more important for recognition

    def to_dict(self) -> Dict:
        result = asdict(self)
        result['category'] = self.category.value
        return result


@dataclass
class VocabularyMatch:
    """Vocabulary match result."""
    matched_term: str
    category: TermCategory
    confidence: float
    position: int
    replacement: str
    metadata: Dict[str, Any]

    def to_dict(self) -> Dict:
        result = asdict(self)
        result['category'] = self.category.value
        return result


@dataclass
class EnhancementResult:
    """Query enhancement result."""
    original_query: str
    enhanced_query: str
    matches: List[VocabularyMatch]
    added_context: List[str]
    confidence_score: float
    metadata: Dict[str, Any]

    def to_dict(self) -> Dict:
        result = asdict(self)
        result['matches'] = [match.to_dict() for match in self.matches]
        result['category'] = self.category.value
        return result


class PlantationVocabulary:
    """
    Plantation-specific vocabulary manager.

    Provides:
    - Term recognition and expansion
    - Multilingual support (Indonesian/English)
    - Context-aware enhancement
    - Synonym matching
    - Abbreviation expansion
    """

    def __init__(self):
        """Initialize plantation vocabulary."""
        self.terms: Dict[str, VocabularyTerm] = {}
        self._load_plantation_vocabulary()
        self.enhancement_history = []
        self.statistics = {
            "total_terms": 0,
            "total_enhancements": 0,
            "avg_matches_per_enhancement": 0.0,
            "category_distribution": {},
            "language_distribution": {"id": 0, "en": 0, "mixed": 0}
        }

    def _load_plantation_vocabulary(self) -> None:
        """Load plantation-specific vocabulary."""
        # Production terms
        self.add_term(VocabularyTerm(
            term="TBS",
            category=TermCategory.PRODUCTION,
            full_definition="tandan buah segar (fresh fruit bunches)",
            synonyms=["fresh fruit bunches", "ffb", "tandan buah"],
            abbreviations=["TBS", "FFB"],
            indonesian_translation="tandan buah segar",
            english_translation="fresh fruit bunches",
            usage_examples=["tampilkan TBS kemarin", "show today's TBS"],
            confidence_weight=0.95
        ))

        self.add_term(VocabularyTerm(
            term="CPO",
            category=TermCategory.PRODUCTION,
            full_definition="crude palm oil",
            synonyms=["crude palm oil", "minyak kelapa"],
            abbreviations=["CPO"],
            indonesian_translation="minyak kelapa mentah",
            english_translation="crude palm oil",
            usage_examples=["cek CPO yield", "show CPO production"],
            confidence_weight=0.95
        ))

        self.add_term(VocabularyTerm(
            term="PK",
            category=TermCategory.PRODUCTION,
            full_definition="palm kernel",
            synonyms=["palm kernel", "biji kelapa"],
            abbreviations=["PK"],
            indonesian_translation="biji kelapa",
            english_translation="palm kernel",
            usage_examples=["cek PK yield", "show palm kernel production"],
            confidence_weight=0.90
        ))

        self.add_term(VocabularyTerm(
            term="BJR",
            category=TermCategory.PRODUCTION,
            full_definition="biji jahit per rod (seed count per rod)",
            synonyms=["seed count", "biji per rod"],
            abbreviations=["BJR"],
            indonesian_translation="biji jahit per rod",
            english_translation="seed count per rod",
            usage_examples=["cek BJR hari ini"],
            confidence_weight=0.70
        ))

        # Quality terms
        self.add_term(VocabularyTerm(
            term="yield",
            category=TermCategory.QUALITY,
            full_definition="extraction rate or efficiency",
            synonyms=["extraction rate", "efisiensi", "tingkat ekstraksi"],
            abbreviations=[],
            indonesian_translation="tingkat ekstraksi",
            english_translation="extraction rate",
            usage_examples=["cek yield CPO", "show extraction rate"],
            confidence_weight=0.90
        ))

        # Budget terms
        self.add_term(VocabularyTerm(
            term="budget",
            category=TermCategory.BUDGET,
            full_definition="budget or financial plan",
            synonyms=["budget", "anggaran", "rencana anggaran"],
            abbreviations=[],
            indonesian_translation="anggaran",
            english_translation="budget",
            usage_examples=["cek budget", "budget vs actual"],
            confidence_weight=0.85
        ))

        self.add_term(VocabularyTerm(
            term="vs",
            category=TermCategory.BUDGET,
            full_definition="versus (comparison)",
            synonyms=["versus", "vs", "dibandingkan dengan"],
            abbreviations=["vs"],
            indonesian_translation="dibandingkan dengan",
            english_translation="versus",
            usage_examples=["budget vs actual"],
            confidence_weight=0.60
        ))

        # Harvesting terms
        self.add_term(VocabularyTerm(
            term="panen",
            category=TermCategory.HARVESTING,
            full_definition="harvest",
            synonyms=["harvest", "panen", "pemangkasan"],
            abbreviations=[],
            indonesian_translation="panen",
            english_translation="harvest",
            usage_examples=["hasil panen kemarin"],
            confidence_weight=0.80
        )))

        # Time-based terms
        self.add_term(VocabularyTerm(
            term="kemarin",
            category=TermCategory.PRODUCTION,
            full_definition="yesterday",
            synonyms=["yesterday", "kemarin", "hari kemarin"],
            abbreviations=[],
            indonesian_translation="kemarin",
            english_translation="yesterday",
            usage_examples=["TBS kemarin", "hasil kemarin"],
            confidence_weight=0.85
        ))

        self.add_term(VocabularyTerm(
            term="hari ini",
            category=TermCategory.PRODUCTION,
            full_definition="today",
            synonyms=["today", "hari ini", "sekarang"],
            abbreviations=[],
            indonesian_translation="hari ini",
            english_translation="today",
            usage_examples=["TBS hari ini", "production hari ini"],
            confidence_weight=0.85
        ))

        # Action terms
        self.add_term(VocabularyTerm(
            term="tampilkan",
            category=TermCategory.PRODUCTION,
            full_definition="show or display",
            synonyms=["show", "tampilkan", "cek", " tampilkan"],
            abbreviations=[],
            indonesian_translation="tampilkan",
            english_translation="show",
            usage_examples=["tampilkan hasil TBS", "tampilkan CPO"],
            confidence_weight=0.90
        ))

        self.add_term(VocabularyTerm(
            term="cek",
            category=TermCategory.PRODUCTION,
            full_definition="check or verify",
            synonyms=["check", "cek", "periksa"],
            abbreviations=[],
            indonesian_translation="cek",
            english_translation="check",
            usage_examples=["cek budget", "cek yield"],
            confidence_weight=0.85
        ))

        # Operational terms
        self.add_term(VocabularyTerm(
            term="hasil",
            category=TermCategory.PRODUCTION,
            full_definition="output or production result",
            synonyms=["output", "hasil", "produksi"],
            abbreviations=[],
            indonesian_translation="hasil",
            english_translation="output",
            usage_examples=["hasil TBS", "hasil produksi"],
            confidence_weight=0.85
        ))

        self.add_term(VocabularyTerm(
            term="efisiensi",
            category=TermCategory.QUALITY,
            full_definition="efficiency",
            synonyms=["efficiency", "efisiensi", "performansi"],
            abbreviations=[],
            indonesian_translation="efisiensi",
            english_translation="efficiency",
            usage_examples=["cek efisiensi", "efisiensi ekstraksi"],
            confidence_weight=0.80
        ))

        self.add_term(VocabularyTerm(
            term="mill",
            category=TermCategory.MILLING,
            full_definition="palm oil mill",
            synonyms=["mill", "palm oil mill", "pabrik kelapa"],
            abbreviations=[],
            indonesian_translation="pabrik kelapa",
            english_translation="palm oil mill",
            usage_examples=["mill efficiency", "kinerja mill"],
            confidence_weight=0.75
        ))

        # Weather terms
        self.add_term(VocabularyTerm(
            term="cuaca",
            category=TermCategory.WEATHER,
            full_definition="weather",
            synonyms=["weather", "cuaca", "kondisi cuaca"],
            abbreviations=[],
            indonesian_translation="cuaca",
            english_translation="weather",
            usage_examples=["cek cuaca", "weather impact"],
            confidence_weight=0.70
        ))

    def add_term(self, term: VocabularyTerm) -> None:
        """Add vocabulary term."""
        self.terms[term.term.lower()] = term
        self.statistics["total_terms"] = len(self.terms)

    async def enhance_query(
        self,
        query: str,
        include_context: bool = True,
        language_hint: Optional[str] = None
    ) -> EnhancementResult:
        """
        Enhance query with plantation vocabulary.

        Args:
            query: Input query
            include_context: Whether to add contextual information
            language_hint: Language hint (id, en, mixed)

        Returns:
            EnhancementResult with enhanced query
        """
        start_time = time.time()

        # Detect language if not provided
        if language_hint is None:
            language_hint = await self._detect_language(query)

        # Find term matches
        matches = await self._find_term_matches(query)

        # Apply enhancements
        enhanced_query = self._apply_enhancements(query, matches, include_context)

        # Calculate confidence score
        confidence = self._calculate_confidence_score(matches)

        # Add contextual information
        added_context = []
        if include_context:
            added_context = self._add_contextual_information(matches)

        processing_time = time.time() - start_time

        result = EnhancementResult(
            original_query=query,
            enhanced_query=enhanced_query,
            matches=matches,
            added_context=added_context,
            confidence_score=confidence,
            metadata={
                "processing_time": processing_time,
                "language_detected": language_hint,
                "enhancements_applied": len(matches),
                "timestamp": datetime.now().isoformat()
            }
        )

        # Update statistics
        self._update_statistics(language_hint, len(matches))

        return result

    async def _find_term_matches(self, query: str) -> List[VocabularyMatch]:
        """Find vocabulary matches in query."""
        matches = []
        query_lower = query.lower()

        for term_key, term_def in self.terms.items():
            # Direct term match
            if term_key in query_lower:
                position = query_lower.find(term_key)
                match = VocabularyMatch(
                    matched_term=term_key,
                    category=term_def.category,
                    confidence=term_def.confidence_weight,
                    position=position,
                    replacement=term_def.full_definition,
                    metadata={
                        "type": "direct_match",
                        "synonyms": term_def.synonyms,
                        "abbreviations": term_def.abbreviations
                    }
                )
                matches.append(match)
                continue

            # Synonym match
            for synonym in term_def.synonyms:
                if synonym.lower() in query_lower:
                    position = query_lower.find(synonym.lower())
                    match = VocabularyMatch(
                        matched_term=synonym,
                        category=term_def.category,
                        confidence=term_def.confidence_weight * 0.9,
                        position=position,
                        replacement=term_def.full_definition,
                        metadata={
                            "type": "synonym_match",
                            "original_term": term_key
                        }
                    )
                    matches.append(match)
                    break

        # Sort matches by position
        matches.sort(key=lambda x: x.position)

        # Remove overlapping matches
        matches = self._remove_overlapping_matches(matches)

        return matches

    def _remove_overlapping_matches(
        self,
        matches: List[VocabularyMatch]
    ) -> List[VocabularyMatch]:
        """Remove overlapping matches, keeping highest confidence."""
        if not matches:
            return matches

        non_overlapping = [matches[0]]

        for current_match in matches[1:]:
            last_match = non_overlapping[-1]
            current_len = len(current_match.matched_term)
            last_len = len(last_match.matched_term)

            # Check if overlaps (within 3 characters)
            if (current_match.position < last_match.position + last_len - 3):
                # Keep the one with higher confidence
                if current_match.confidence > last_match.confidence:
                    non_overlapping[-1] = current_match
            else:
                non_overlapping.append(current_match)

        return non_overlapping

    def _apply_enhancements(
        self,
        query: str,
        matches: List[VocabularyMatch],
        include_context: bool
    ) -> str:
        """Apply enhancements to query."""
        enhanced = query

        # Replace terms with full definitions (for ambiguous terms)
        for match in matches:
            # Only expand if it's an abbreviation or unclear term
            if match.matched_term.isupper() or len(match.matched_term) <= 3:
                enhanced = enhanced.replace(
                    match.matched_term,
                    match.replacement
                )

        return enhanced

    def _calculate_confidence_score(self, matches: List[VocabularyMatch]) -> float:
        """Calculate confidence score for enhancement."""
        if not matches:
            return 0.5  # Neutral confidence for no matches

        # Weighted average of match confidences
        total_weight = sum(match.confidence for match in matches)
        avg_confidence = total_weight / len(matches)

        # Bonus for multiple matches
        match_bonus = min(len(matches) * 0.05, 0.20)

        return min(1.0, avg_confidence + match_bonus)

    def _add_contextual_information(
        self,
        matches: List[VocabularyMatch]
    ) -> List[str]:
        """Add contextual information based on matches."""
        context = []

        # Add category-based context
        categories = set(match.category for match in matches)

        if TermCategory.PRODUCTION in categories:
            context.append("Production-related query")

        if TermCategory.BUDGET in categories:
            context.append("Budget/financial query")

        if TermCategory.QUALITY in categories:
            context.append("Quality/efficiency query")

        # Add time context
        for match in matches:
            if match.matched_term in ["kemarin", "yesterday"]:
                context.append("Query refers to previous day")
            if match.matched_term in ["hari ini", "today"]:
                context.append("Query refers to current day")

        return list(set(context))

    async def _detect_language(self, query: str) -> str:
        """Detect query language."""
        # Count Indonesian vs English indicators
        indonesian_words = {
            "tampilkan", "cek", "hasil", "kemarin", "hari ini", "panen",
            "budget", "vs", "cuaca", "efisiensi", "mill", "cp"
        }
        english_words = {
            "show", "check", "output", "yesterday", "today", "harvest",
            "versus", "weather", "efficiency", "yield", "production"
        }

        query_lower = query.lower()
        id_score = sum(1 for word in indonesian_words if word in query_lower)
        en_score = sum(1 for word in english_words if word in query_lower)

        if id_score > 0 and en_score > 0:
            return "mixed"
        elif id_score > en_score:
            return "id"
        else:
            return "en"

    def _update_statistics(self, language: str, match_count: int) -> None:
        """Update vocabulary statistics."""
        self.statistics["total_enhancements"] += 1

        # Update language distribution
        if language in self.statistics["language_distribution"]:
            self.statistics["language_distribution"][language] += 1

        # Update average matches
        total = self.statistics["total_enhancements"]
        current_avg = self.statistics["avg_matches_per_enhancement"]
        self.statistics["avg_matches_per_enhancement"] = (
            (current_avg * (total - 1) + match_count) / total
        )

    def get_all_terms(self) -> List[VocabularyTerm]:
        """Get all vocabulary terms."""
        return list(self.terms.values())

    def get_terms_by_category(self, category: TermCategory) -> List[VocabularyTerm]:
        """Get terms by category."""
        return [
            term for term in self.terms.values()
            if term.category == category
        ]

    def search_terms(self, query: str) -> List[VocabularyTerm]:
        """Search terms by query."""
        results = []
        query_lower = query.lower()

        for term in self.terms.values():
            # Search in term, synonyms, and definitions
            searchable_text = " ".join([
                term.term,
                term.full_definition,
                " ".join(term.synonyms),
                " ".join(term.abbreviations)
            ]).lower()

            if query_lower in searchable_text:
                results.append(term)

        return results

    def add_custom_term(self, term: str, category: TermCategory) -> bool:
        """
        Add custom term dynamically.

        Args:
            term: Term to add
            category: Category of term

        Returns:
            True if added successfully
        """
        # Check if term already exists
        if term.lower() in self.terms:
            return False

        # Create basic term definition
        new_term = VocabularyTerm(
            term=term,
            category=category,
            full_definition=term,
            synonyms=[],
            abbreviations=[],
            indonesian_translation=None,
            english_translation=None,
            usage_examples=[],
            confidence_weight=0.5
        )

        self.add_term(new_term)
        return True

    def get_vocabulary_statistics(self) -> Dict[str, Any]:
        """Get vocabulary statistics."""
        # Calculate category distribution
        category_dist = {}
        for term in self.terms.values():
            category = term.category.value
            category_dist[category] = category_dist.get(category, 0) + 1

        return {
            "status": "success",
            "statistics": {
                "total_terms": self.statistics["total_terms"],
                "total_enhancements": self.statistics["total_enhancements"],
                "avg_matches_per_enhancement": round(
                    self.statistics["avg_matches_per_enhancement"], 2
                )
            },
            "category_distribution": category_dist,
            "language_distribution": self.statistics["language_distribution"],
            "supported_languages": ["id", "en", "mixed"],
            "capabilities": [
                "term_recognition",
                "synonym_matching",
                "abbreviation_expansion",
                "multilingual_support",
                "context_enhancement",
                "dynamic_addition"
            ]
        }

    def export_vocabulary(self) -> Dict[str, Any]:
        """Export vocabulary to dictionary."""
        return {
            "terms": {term.term: term.to_dict() for term in self.terms.values()},
            "statistics": self.statistics,
            "exported_at": datetime.now().isoformat()
        }

    def import_vocabulary(self, vocabulary_data: Dict[str, Any]) -> None:
        """Import vocabulary from dictionary."""
        terms_data = vocabulary_data.get("terms", {})

        for term_key, term_dict in terms_data.items():
            category = TermCategory(term_dict["category"])
            term = VocabularyTerm(**term_dict)
            term.category = category
            self.terms[term_key] = term

        self.statistics["total_terms"] = len(self.terms)

    def clear_history(self) -> None:
        """Clear enhancement history."""
        self.enhancement_history.clear()
        self.statistics = {
            "total_terms": len(self.terms),
            "total_enhancements": 0,
            "avg_matches_per_enhancement": 0.0,
            "category_distribution": {},
            "language_distribution": {"id": 0, "en": 0, "mixed": 0}
        }
