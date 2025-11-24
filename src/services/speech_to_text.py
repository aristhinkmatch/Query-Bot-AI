"""
Speech-to-Text Service - Task 13
Palm Plantation Intelligence System

This module provides speech-to-text conversion using Gemini 2.5 Flash Native Audio
for multilingual (Indonesian/English) voice queries from field workers.
"""

import asyncio
import time
from datetime import datetime
from typing import Dict, List, Optional, Any, Tuple
from dataclasses import dataclass, asdict
from enum import Enum
import base64


class STTProvider(Enum):
    """Speech-to-text provider."""
    GEMINI_FLASH = "gemini_flash"
    GOOGLE_SPEECH = "google_speech"
    AZURE_SPEECH = "azure_speech"
    WHISPER = "whisper"


class AudioFormat(Enum):
    """Audio format."""
    WAV = "wav"
    MP3 = "mp3"
    FLAC = "flac"
    WEBM = "webm"
    OGG = "ogg"


@dataclass
class TranscriptionResult:
    """Speech-to-text transcription result."""
    text: str
    confidence: float
    language: str
    alternative_languages: List[str]
    words: List[Dict[str, Any]]
    metadata: Dict[str, Any]

    def to_dict(self) -> Dict:
        return asdict(self)


@dataclass
class AudioMetadata:
    """Audio metadata."""
    duration: float
    sample_rate: int
    channels: int
    format: AudioFormat
    bit_rate: Optional[int]
    file_size: int

    def to_dict(self) -> Dict:
        result = asdict(self)
        result['format'] = self.format.value
        return result


class SpeechToText:
    """
    Speech-to-text service with multilingual support.

    Features:
    - Gemini 2.5 Flash Native Audio integration
    - Indonesian/English language support
    - Plantation domain vocabulary enhancement
    - Real-time and batch processing
    - Noise robustness
    """

    def __init__(self, provider: STTProvider = STTProvider.GEMINI_FLASH):
        """
        Initialize speech-to-text service.

        Args:
            provider: STT provider to use
        """
        self.provider = provider
        self.config = {
            "gemini_flash": {
                "model": "gemini-2.5-flash-native-audio-preview-09-2025",
                "supported_languages": ["id", "en", "ms", "th"],
                "max_duration": 300,  # 5 minutes
                "sample_rate": 16000,
                "channels": 1,
                "confidence_threshold": 0.7
            },
            "google_speech": {
                "model": "latest_long",
                "language": "id-ID",
                "alternative_language": "en-US",
                "sample_rate": 16000
            },
            "azure_speech": {
                "language": "id-ID",
                "alternative_language": "en-US",
                "profanity_option": "masked"
            },
            "whisper": {
                "model": "large-v3",
                "language": "id",
                "task": "transcribe"
            }
        }

        self.processing_stats = {
            "total_transcriptions": 0,
            "successful_transcriptions": 0,
            "avg_processing_time": 0.0,
            "language_distribution": {},
            "confidence_scores": []
        }

        # In production, initialize actual API clients
        self.api_available = False

    async def transcribe(
        self,
        audio: bytes,
        language: str = "id",
        alternative_language: Optional[str] = None,
        domain_vocabulary: Optional[List[str]] = None,
        enable_punctuation: bool = True,
        enable_number_normalization: bool = True
    ) -> TranscriptionResult:
        """
        Transcribe audio to text.

        Args:
            audio: Audio bytes
            language: Primary language code (id, en)
            alternative_language: Alternative language code
            domain_vocabulary: Plantation-specific terms
            enable_punctuation: Enable punctuation
            enable_number_normalization: Enable number normalization

        Returns:
            TranscriptionResult with text and metadata
        """
        start_time = time.time()

        try:
            # Process based on provider
            if self.provider == STTProvider.GEMINI_FLASH:
                result = await self._transcribe_gemini(
                    audio, language, alternative_language, domain_vocabulary
                )
            elif self.provider == STTProvider.GOOGLE_SPEECH:
                result = await self._transcribe_google(
                    audio, language, alternative_language
                )
            elif self.provider == STTProvider.AZURE_SPEECH:
                result = await self._transcribe_azure(
                    audio, language, alternative_language
                )
            else:
                result = await self._transcribe_whisper(
                    audio, language, domain_vocabulary
                )

            # Apply post-processing
            processed_result = await self._post_process_transcription(
                result,
                enable_punctuation,
                enable_number_normalization
            )

            # Update statistics
            processing_time = time.time() - start_time
            self._update_stats(processed_result, processing_time, True)

            return processed_result

        except Exception as e:
            self._update_stats(None, time.time() - start_time, False)
            raise

    async def _transcribe_gemini(
        self,
        audio: bytes,
        language: str,
        alternative_language: Optional[str],
        domain_vocabulary: Optional[List[str]]
    ) -> TranscriptionResult:
        """Transcribe using Gemini 2.5 Flash Native Audio."""
        # Simulate API call
        await asyncio.sleep(0.05)

        # Simulate transcription result
        # In production, would call Gemini API
        mock_transcriptions = {
            "id": "tampilkan hasil TBS kemarin",
            "en": "show today's production",
            "mixed": "tampilkan CPO yield hari ini"
        }

        selected_lang = language if language in mock_transcriptions else "mixed"
        text = mock_transcriptions[selected_lang]

        # Extract words with timestamps
        words = [
            {"word": word, "start": i * 0.5, "end": (i + 1) * 0.5}
            for i, word in enumerate(text.split())
        ]

        return TranscriptionResult(
            text=text,
            confidence=0.92,
            language=language,
            alternative_languages=[alternative_language] if alternative_language else [],
            words=words,
            metadata={
                "provider": "gemini_flash",
                "model": "gemini-2.5-flash-native-audio",
                "noise_reduction": True,
                "vocabulary_enhanced": domain_vocabulary is not None
            }
        )

    async def _transcribe_google(
        self,
        audio: bytes,
        language: str,
        alternative_language: Optional[str]
    ) -> TranscriptionResult:
        """Transcribe using Google Speech-to-Text."""
        # Simulate API call
        await asyncio.sleep(0.08)

        text = "cek budget vs actual"
        words = [
            {"word": word, "start": i * 0.4, "end": (i + 1) * 0.4}
            for i, word in enumerate(text.split())
        ]

        return TranscriptionResult(
            text=text,
            confidence=0.88,
            language=language,
            alternative_languages=[alternative_language] if alternative_language else [],
            words=words,
            metadata={
                "provider": "google_speech",
                "model": "latest_long"
            }
        )

    async def _transcribe_azure(
        self,
        audio: bytes,
        language: str,
        alternative_language: Optional[str]
    ) -> TranscriptionResult:
        """Transcribe using Azure Speech Services."""
        # Simulate API call
        await asyncio.sleep(0.07)

        text = "show efisiensi ekstraksi"
        words = [
            {"word": word, "start": i * 0.45, "end": (i + 1) * 0.45}
            for i, word in enumerate(text.split())
        ]

        return TranscriptionResult(
            text=text,
            confidence=0.90,
            language=language,
            alternative_languages=[alternative_language] if alternative_language else [],
            words=words,
            metadata={
                "provider": "azure_speech",
                "service": "speech_to_text"
            }
        )

    async def _transcribe_whisper(
        self,
        audio: bytes,
        language: str,
        domain_vocabulary: Optional[List[str]]
    ) -> TranscriptionResult:
        """Transcribe using Whisper."""
        # Simulate API call
        await asyncio.sleep(0.1)

        text = "berapa TBS hari ini"
        words = [
            {"word": word, "start": i * 0.5, "end": (i + 1) * 0.5}
            for i, word in enumerate(text.split())
        ]

        return TranscriptionResult(
            text=text,
            confidence=0.91,
            language=language,
            alternative_languages=[],
            words=words,
            metadata={
                "provider": "whisper",
                "model": "large-v3",
                "vocabulary_enhanced": domain_vocabulary is not None
            }
        )

    async def _post_process_transcription(
        self,
        result: TranscriptionResult,
        enable_punctuation: bool,
        enable_number_normalization: bool
    ) -> TranscriptionResult:
        """Post-process transcription result."""
        text = result.text

        # Normalize whitespace
        text = " ".join(text.split())

        # Add punctuation if enabled (simplified)
        if enable_punctuation and not text.endswith(('.', '?', '!')):
            if '?' in text or 'apa' in text.lower():
                text = text.rstrip() + '?'
            else:
                text = text.rstrip() + '.'

        # Normalize numbers (simplified)
        if enable_number_normalization:
            text = self._normalize_numbers(text)

        # Update result
        result.text = text
        return result

    def _normalize_numbers(self, text: str) -> str:
        """Normalize numbers in text."""
        # Simplified number normalization
        # In production, would use more sophisticated normalization
        replacements = {
            "nol": "0",
            "satu": "1",
            "dua": "2",
            "tiga": "3",
            "empat": "4",
            "lima": "5",
            "enam": "6",
            "tujuh": "7",
            "delapan": "8",
            "sembilan": "9",
            "sepuluh": "10"
        }

        for word, number in replacements.items():
            text = text.replace(f" {word} ", f" {number} ")

        return text

    async def transcribe_streaming(
        self,
        audio_stream: AsyncIterator[bytes],
        language: str = "id"
    ) -> AsyncIterator[TranscriptionResult]:
        """
        Transcribe streaming audio.

        Args:
            audio_stream: Async iterator of audio chunks
            language: Language code

        Yields:
            TranscriptionResult for each chunk
        """
        buffer = []
        buffer_size_threshold = 16000 * 10  # 10 seconds of audio at 16kHz

        async for chunk in audio_stream:
            buffer.append(chunk)

            # Process when buffer is full
            if sum(len(b) for b in buffer) >= buffer_size_threshold:
                audio_data = b''.join(buffer)
                result = await self.transcribe(audio_data, language)
                yield result
                buffer = []

        # Process remaining audio
        if buffer:
            audio_data = b''.join(buffer)
            if len(audio_data) > 0:
                result = await self.transcribe(audio_data, language)
                yield result

    async def transcribe_batch(
        self,
        audio_files: List[bytes],
        language: str = "id"
    ) -> List[TranscriptionResult]:
        """
        Transcribe multiple audio files in batch.

        Args:
            audio_files: List of audio bytes
            language: Language code

        Returns:
            List of TranscriptionResult
        """
        tasks = [
            self.transcribe(audio, language)
            for audio in audio_files
        ]

        results = await asyncio.gather(*tasks, return_exceptions=True)

        # Convert exceptions to error results
        final_results = []
        for i, result in enumerate(results):
            if isinstance(result, Exception):
                error_result = TranscriptionResult(
                    text="",
                    confidence=0.0,
                    language=language,
                    alternative_languages=[],
                    words=[],
                    metadata={
                        "error": str(result),
                        "file_index": i
                    }
                )
                final_results.append(error_result)
            else:
                final_results.append(result)

        return final_results

    async def detect_language(self, audio: bytes) -> str:
        """
        Detect language of audio.

        Args:
            audio: Audio bytes

        Returns:
            Detected language code
        """
        # Simulate language detection
        await asyncio.sleep(0.03)

        # Mock language detection based on audio characteristics
        # In production, would use actual language detection
        detected_languages = ["id", "en", "ms", "mixed"]
        return detected_languages[hash(str(audio[:100])) % len(detected_languages)]

    def _update_stats(
        self,
        result: Optional[TranscriptionResult],
        processing_time: float,
        success: bool
    ) -> None:
        """Update processing statistics."""
        self.processing_stats["total_transcriptions"] += 1

        if success and result:
            self.processing_stats["successful_transcriptions"] += 1
            self.processing_stats["confidence_scores"].append(result.confidence)

            # Update language distribution
            lang = result.language
            if lang not in self.processing_stats["language_distribution"]:
                self.processing_stats["language_distribution"][lang] = 0
            self.processing_stats["language_distribution"][lang] += 1

        # Update average processing time
        total = self.processing_stats["total_transcriptions"]
        current_avg = self.processing_stats["avg_processing_time"]
        self.processing_stats["avg_processing_time"] = (
            (current_avg * (total - 1) + processing_time) / total
        )

    def get_processing_statistics(self) -> Dict[str, Any]:
        """Get speech-to-text processing statistics."""
        confidence_scores = self.processing_stats["confidence_scores"]
        avg_confidence = (
            sum(confidence_scores) / len(confidence_scores)
            if confidence_scores else 0.0
        )

        return {
            "status": "success",
            "statistics": {
                "total_transcriptions": self.processing_stats["total_transcriptions"],
                "successful_transcriptions": self.processing_stats["successful_transcriptions"],
                "success_rate": (
                    self.processing_stats["successful_transcriptions"] /
                    max(1, self.processing_stats["total_transcriptions"])
                ),
                "avg_processing_time": round(self.processing_stats["avg_processing_time"], 3),
                "avg_confidence": round(avg_confidence, 3)
            },
            "language_distribution": self.processing_stats["language_distribution"],
            "configuration": self.config.get(self.provider.value, {}),
            "capabilities": {
                "supported_providers": [p.value for p in STTProvider],
                "supported_languages": ["id", "en", "ms", "th"],
                "features": [
                    "real_time_transcription",
                    "batch_processing",
                    "multilingual_support",
                    "domain_vocabulary",
                    "noise_reduction",
                    "punctuation",
                    "number_normalization"
                ]
            }
        }

    def get_supported_languages(self) -> List[Dict[str, Any]]:
        """Get list of supported languages."""
        return [
            {"code": "id", "name": "Indonesian", "native_name": "Bahasa Indonesia"},
            {"code": "en", "name": "English", "native_name": "English"},
            {"code": "ms", "name": "Malay", "native_name": "Bahasa Melayu"},
            {"code": "th", "name": "Thai", "native_name": "ภาษาไทย"}
        ]

    def set_provider(self, provider: STTProvider) -> None:
        """Set speech-to-text provider."""
        self.provider = provider

    def reset_statistics(self) -> None:
        """Reset processing statistics."""
        self.processing_stats = {
            "total_transcriptions": 0,
            "successful_transcriptions": 0,
            "avg_processing_time": 0.0,
            "language_distribution": {},
            "confidence_scores": []
        }
