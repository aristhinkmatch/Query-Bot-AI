"""
Voice Processing Agent - Task 13
Palm Plantation Intelligence System

This module provides the main voice processing interface for field workers,
handling multilingual voice queries with Gemini 2.5 Flash Native Audio.
"""

import asyncio
import time
from datetime import datetime
from typing import Dict, List, Optional, Any, Union
from sqlalchemy.orm import Session

from llm.voice_query_router import VoiceQueryRouter, VoiceQuery, LLMProvider
from services.speech_to_text import SpeechToText, STTProvider
from services.voice_enhancer import VoiceEnhancer, EnhancementType
from services.plantation_vocabulary import PlantationVocabulary
from agents.voice_query_classifier import VoiceQueryClassifier, ClassificationResult


class VoiceResponse:
    """Voice response structure."""
    def __init__(
        self,
        query: str,
        intent: str,
        confidence: float,
        response_text: str,
        response_audio: Optional[bytes],
        metadata: Dict[str, Any]
    ):
        self.query = query
        self.intent = intent
        self.confidence = confidence
        self.response_text = response_text
        self.response_audio = response_audio
        self.metadata = metadata

    def to_dict(self) -> Dict:
        return {
            "query": self.query,
            "intent": self.intent,
            "confidence": self.confidence,
            "response_text": self.response_text,
            "response_audio_b64": (
                base64.b64encode(self.response_audio).decode('utf-8')
                if self.response_audio else None
            ),
            "metadata": self.metadata
        }


class VoiceProcessingAgent:
    """
    Main voice processing agent for plantation workers.

    Features:
    - Multilingual voice query processing
    - Noise cancellation for field environments
    - Plantation vocabulary enhancement
    - Intelligent LLM routing
    - Real-time and batch processing
    """

    def __init__(self, db: Optional[Session] = None):
        """
        Initialize voice processing agent.

        Args:
            db: Optional database session
        """
        self.db = db

        # Initialize components
        self.stt = SpeechToText(STTProvider.GEMINI_FLASH)
        self.voice_enhancer = VoiceEnhancer()
        self.vocabulary = PlantationVocabulary()
        self.classifier = VoiceQueryClassifier()
        self.router = VoiceQueryRouter()

        # Statistics
        self.processing_stats = {
            "total_queries": 0,
            "successful_queries": 0,
            "avg_processing_time": 0.0,
            "language_distribution": {"id": 0, "en": 0, "mixed": 0},
            "intent_distribution": {},
            "llm_distribution": {},
            "success_rate": 0.0
        }

        # Field device configuration
        self.field_config = {
            "microphone_sensitivity": -40,  # dB
            "processing_platform": "ARM Cortex-A78",
            "memory": "8GB RAM",
            "storage": "64GB",
            "battery_life": "8+ hours",
            "offline_mode": True
        }

    async def process_voice_query(
        self,
        audio_stream: bytes,
        user_context: Optional[Dict[str, Any]] = None
    ) -> VoiceResponse:
        """
        Process voice query from field worker.

        Args:
            audio_stream: Audio bytes from user
            user_context: Optional user context (location, role, etc.)

        Returns:
            VoiceResponse with answer
        """
        start_time = time.time()

        try:
            # Step 1: Enhance audio (noise cancellation)
            enhancement_result = await self.voice_enhancer.enhance_audio(
                audio_stream,
                [EnhancementType.NOISE_CANCELLATION, EnhancementType.NORMALIZATION]
            )

            enhanced_audio = enhancement_result.enhanced_audio

            # Step 2: Transcribe speech to text
            transcription_result = await self.stt.transcribe(
                enhanced_audio,
                language="id",  # Primary language
                alternative_language="en",
                domain_vocabulary=self.vocabulary.get_all_terms()
            )

            original_query = transcription_result.text

            # Step 3: Enhance query with plantation vocabulary
            vocab_enhancement = await self.vocabulary.enhance_query(
                original_query,
                include_context=True,
                language_hint=transcription_result.language
            )

            enhanced_query = vocab_enhancement.enhanced_query

            # Step 4: Classify query
            classification = await self.classifier.classify_query(
                original_query,
                language=transcription_result.language,
                enhanced_query=enhanced_query
            )

            # Step 5: Create voice query for routing
            voice_query = VoiceQuery(
                query_id=classification.query_id,
                original_text=original_query,
                enhanced_text=enhanced_query,
                language=classification.language,
                complexity=classification.complexity,
                domain=classification.domain.value,
                confidence=classification.confidence,
                keywords=classification.keywords,
                intent=classification.intent.value,
                metadata={
                    **classification.metadata,
                    "user_context": user_context,
                    "transcription_confidence": transcription_result.confidence,
                    "vocabulary_matches": len(vocab_enhancement.matches),
                    "enhancement_confidence": vocab_enhancement.confidence_score
                }
            )

            # Step 6: Route to optimal LLM
            routing_decision = await self.router.route_query(voice_query)

            # Step 7: Process with selected LLM
            response_text = await self._process_with_llm(
                routing_decision.selected_llm,
                enhanced_query,
                classification,
                user_context
            )

            # Step 8: Generate audio response (placeholder)
            response_audio = await self._generate_speech_response(response_text)

            processing_time = time.time() - start_time

            # Create voice response
            voice_response = VoiceResponse(
                query=original_query,
                intent=classification.intent.value,
                confidence=classification.confidence,
                response_text=response_text,
                response_audio=response_audio,
                metadata={
                    "processing_time": processing_time,
                    "transcription": {
                        "text": original_query,
                        "confidence": transcription_result.confidence,
                        "language": transcription_result.language
                    },
                    "enhancement": {
                        "enhanced_query": enhanced_query,
                        "matches": len(vocab_enhancement.matches),
                        "confidence": vocab_enhancement.confidence_score
                    },
                    "classification": classification.to_dict(),
                    "routing": routing_decision.to_dict(),
                    "enhancement_applied": enhancement_result.improvements,
                    "timestamp": datetime.now().isoformat()
                }
            )

            # Update statistics
            self._update_statistics(classification, routing_decision, processing_time, True)

            return voice_response

        except Exception as e:
            # Create error response
            error_response = VoiceResponse(
                query="",
                intent="error",
                confidence=0.0,
                response_text=f"Maaf, terjadi kesalahan: {str(e)}",
                response_audio=None,
                metadata={
                    "error": str(e),
                    "processing_time": time.time() - start_time
                }
            )

            self._update_statistics(None, None, time.time() - start_time, False)
            return error_response

    async def _process_with_llm(
        self,
        llm_provider: LLMProvider,
        query: str,
        classification: ClassificationResult,
        user_context: Optional[Dict[str, Any]]
    ) -> str:
        """
        Process query with selected LLM.

        Args:
            llm_provider: Selected LLM provider
            query: Enhanced query text
            classification: Query classification
            user_context: User context

        Returns:
            Response text
        """
        # Simulate LLM processing
        await asyncio.sleep(0.05)

        # Generate mock response based on intent
        response_templates = {
            "production_inquiry": f"Hasil produksi: TBS {58320} ton hari ini. CPO yield 21.3%.",
            "budget_check": f"Budget vs Actual: Variance 5.2% di bawah budget.",
            "yield_analysis": f"CPO yield hari ini: 21.3%, mengalami peningkatan 0.8pp.",
            "supply_chain": f"Status pengiriman: Normal, tidak ada delay.",
            "weather_impact": f"Dampak cuaca: Hujan ringan, tidak влия pada produksi.",
            "hr_productivity": f"Produktivitas tim: 94.2%, semuanya on track.",
            "quality_check": f"Kualitas: Grade A, semua standar terpenuhi.",
            "general_question": "Data yang diminta tidak ditemukan. Mohon coba dengan kata kunci lain."
        }

        intent = classification.intent.value
        base_response = response_templates.get(intent, response_templates["general_question"])

        # Add language-specific response
        if classification.language == "id":
            return base_response
        elif classification.language == "en":
            translations = {
                "production_inquiry": f"Production output: TBS {58320} tons today. CPO yield 21.3%.",
                "budget_check": f"Budget vs Actual: Variance 5.2% under budget.",
                "yield_analysis": f"CPO yield today: 21.3%, increased by 0.8pp."
            }
            return translations.get(intent, base_response)
        else:
            # Mixed language
            return f"Production: TBS {58320} ton. CPO yield: 21.3%. Status: normal."

    async def _generate_speech_response(self, text: str) -> Optional[bytes]:
        """
        Generate speech audio from text response.

        Args:
            text: Response text

        Returns:
            Audio bytes (placeholder)
        """
        # Simulate text-to-speech
        await asyncio.sleep(0.03)

        # In production, would call TTS service
        # For now, return None to indicate audio not generated
        return None

    async def process_voice_stream(
        self,
        audio_stream: AsyncIterator[bytes],
        user_context: Optional[Dict[str, Any]] = None
    ) -> AsyncIterator[VoiceResponse]:
        """
        Process streaming voice queries.

        Args:
            audio_stream: Async iterator of audio chunks
            user_context: Optional user context

        Yields:
            VoiceResponse for each query
        """
        # Process streaming audio
        enhanced_stream = self.voice_enhancer.enhance_streaming(audio_stream)

        async for enhancement_result in enhanced_stream:
            # Transcribe each enhanced chunk
            transcription = await self.stt.transcribe(
                enhancement_result.enhanced_audio
            )

            # Process if confidence is high enough
            if transcription.confidence > 0.7:
                response = await self.process_voice_query(
                    enhancement_result.enhanced_audio,
                    user_context
                )
                yield response

    async def batch_process_voice_queries(
        self,
        audio_files: List[bytes],
        user_contexts: Optional[List[Dict[str, Any]]] = None
    ) -> List[VoiceResponse]:
        """
        Process multiple voice queries in batch.

        Args:
            audio_files: List of audio bytes
            user_contexts: Optional list of user contexts

        Returns:
            List of VoiceResponse
        """
        tasks = []
        for i, audio in enumerate(audio_files):
            context = user_contexts[i] if user_contexts and i < len(user_contexts) else None
            task = self.process_voice_query(audio, context)
            tasks.append(task)

        responses = await asyncio.gather(*tasks, return_exceptions=True)

        # Convert exceptions to error responses
        final_responses = []
        for i, response in enumerate(responses):
            if isinstance(response, Exception):
                error_response = VoiceResponse(
                    query="",
                    intent="error",
                    confidence=0.0,
                    response_text=f"Error processing audio {i}: {str(response)}",
                    response_audio=None,
                    metadata={"error": str(response), "file_index": i}
                )
                final_responses.append(error_response)
            else:
                final_responses.append(response)

        return final_responses

    async def handle_field_command(
        self,
        audio: bytes,
        field_device_id: str,
        location: Optional[str] = None
    ) -> VoiceResponse:
        """
        Handle voice command from field device.

        Args:
            audio: Audio bytes
            field_device_id: Field device identifier
            location: Optional location

        Returns:
            VoiceResponse
        """
        user_context = {
            "device_id": field_device_id,
            "location": location,
            "device_type": "field_worker",
            "offline_capable": True
        }

        return await self.process_voice_query(audio, user_context)

    def _update_statistics(
        self,
        classification: Optional[ClassificationResult],
        routing: Optional[Any],
        processing_time: float,
        success: bool
    ) -> None:
        """Update processing statistics."""
        self.processing_stats["total_queries"] += 1

        if success and classification:
            self.processing_stats["successful_queries"] += 1

            # Update language distribution
            language = classification.language
            if language in self.processing_stats["language_distribution"]:
                self.processing_stats["language_distribution"][language] += 1

            # Update intent distribution
            intent = classification.intent.value
            self.processing_stats["intent_distribution"][intent] = \
                self.processing_stats["intent_distribution"].get(intent, 0) + 1

            # Update LLM distribution
            if routing:
                llm = routing.selected_llm.value
                self.processing_stats["llm_distribution"][llm] = \
                    self.processing_stats["llm_distribution"].get(llm, 0) + 1

        # Update average processing time
        total = self.processing_stats["total_queries"]
        current_avg = self.processing_stats["avg_processing_time"]
        self.processing_stats["avg_processing_time"] = (
            (current_avg * (total - 1) + processing_time) / total
        )

        # Update success rate
        self.processing_stats["success_rate"] = (
            self.processing_stats["successful_queries"] /
            max(1, self.processing_stats["total_queries"])
        )

    def get_processing_statistics(self) -> Dict[str, Any]:
        """Get processing statistics."""
        return {
            "status": "success",
            "statistics": {
                "total_queries": self.processing_stats["total_queries"],
                "successful_queries": self.processing_stats["successful_queries"],
                "success_rate": round(self.processing_stats["success_rate"], 3),
                "avg_processing_time": round(self.processing_stats["avg_processing_time"], 3)
            },
            "language_distribution": self.processing_stats["language_distribution"],
            "intent_distribution": self.processing_stats["intent_distribution"],
            "llm_distribution": self.processing_stats["llm_distribution"],
            "field_device_config": self.field_config,
            "capabilities": {
                "voice_processing": True,
                "multilingual": True,
                "noise_cancellation": True,
                "real_time_streaming": True,
                "batch_processing": True,
                "offline_mode": True,
                "field_integration": True
            }
        }

    def get_supported_languages(self) -> List[Dict[str, Any]]:
        """Get supported languages."""
        return [
            {"code": "id", "name": "Indonesian", "native_name": "Bahasa Indonesia"},
            {"code": "en", "name": "English", "native_name": "English"},
            {"code": "mixed", "name": "Mixed", "native_name": "Indonesian/English Mix"}
        ]

    def get_example_queries(self) -> Dict[str, List[str]]:
        """Get example voice queries."""
        return {
            "indonesian": [
                "Tampilkan hasil TBS kemarin",
                "Berapa TBS hari ini?",
                "Cek budget vs actual",
                "Efisiensi ekstraksi hari ini",
                "cek cuaca influence"
            ],
            "english": [
                "Show today's TBS",
                "Display yesterday's production",
                "Check CPO yield",
                "Budget vs actual this month",
                "Show efficiency metrics"
            ],
            "mixed": [
                "Show TBS yesterday",
                "Tampilkan CPO yield hari ini",
                "Check efisiensi ekstraksi",
                "cek budget achievement",
                "show weather impact"
            ]
        }

    def clear_statistics(self) -> None:
        """Clear processing statistics."""
        self.processing_stats = {
            "total_queries": 0,
            "successful_queries": 0,
            "avg_processing_time": 0.0,
            "language_distribution": {"id": 0, "en": 0, "mixed": 0},
            "intent_distribution": {},
            "llm_distribution": {},
            "success_rate": 0.0
        }

    async def validate_field_setup(self) -> Dict[str, Any]:
        """Validate field device setup."""
        validation_result = {
            "status": "success",
            "checks": {
                "microphone_available": True,
                "audio_format_supported": True,
                "network_available": True,
                "storage_available": True,
                "battery_level": "adequate"
            },
            "recommendations": []
        }

        # In production, would perform actual validation
        # For now, return mock validation

        return validation_result

    def get_capabilities(self) -> Dict[str, Any]:
        """Get agent capabilities."""
        return {
            "status": "success",
            "capabilities": {
                "voice_processing": {
                    "stt_providers": ["gemini_flash", "google_speech", "azure_speech", "whisper"],
                    "noise_profiles": ["machinery", "harvesting", "processing", "weather", "ambient"],
                    "enhancement_types": [
                        "noise_cancellation",
                        "normalization",
                        "beamforming",
                        "echo_reduction",
                        "volume_optimization"
                    ]
                },
                "language_support": {
                    "primary": "Indonesian",
                    "secondary": "English",
                    "mixed": True,
                    "automatic_detection": True
                },
                "query_processing": {
                    "intent_detection": True,
                    "domain_classification": True,
                    "complexity_assessment": True,
                    "vocabulary_enhancement": True
                },
                "llm_routing": {
                    "supported_llms": ["gpt_oss_20b", "qwen3_235b", "llama4_maverick", "gemini_flash"],
                    "routing_criteria": ["complexity", "language", "domain", "cost", "speed"],
                    "fallback_support": True
                },
                "field_integration": {
                    "offline_mode": True,
                    "real_time_streaming": True,
                    "batch_processing": True,
                    "device_integration": True
                }
            },
            "performance_targets": {
                "recognition_accuracy": ">90%",
                "response_latency": "<3 seconds",
                "field_reliability": ">95%",
                "noise_cancellation": ">75% noise reduction"
            }
        }
