"""
Voice Query Validation Models
Handles voice-transcribed query processing and validation for voice-first integration
"""

from pydantic import BaseModel, validator
from typing import Optional, List, Dict, Any
from datetime import datetime


class VoiceQueryRequest(BaseModel):
    """Request model for voice-transcribed queries"""
    
    transcribed_text: str
    original_audio_duration: Optional[float] = None
    voice_confidence_score: Optional[float] = None
    domain_context: Optional[str] = None
    session_id: Optional[str] = None
    user_id: Optional[str] = None
    language: Optional[str] = "id"  # Indonesian by default
    transcription_timestamp: datetime
    
    @validator('transcribed_text')
    def validate_transcribed_text(cls, v):
        if not v or len(v.strip()) == 0:
            raise ValueError('Transcribed text cannot be empty')
        if len(v) > 1000:
            raise ValueError('Transcribed text too long (max 1000 characters)')
        return v.strip()
    
    @validator('voice_confidence_score')
    def validate_confidence_score(cls, v):
        if v is not None and (v < 0.0 or v > 1.0):
            raise ValueError('Voice confidence score must be between 0.0 and 1.0')
        return v
    
    @validator('domain_context')
    def validate_domain_context(cls, v):
        valid_domains = ['financial', 'operational', 'production', 'analytics', 'general']
        if v is not None and v not in valid_domains:
            raise ValueError(f'Domain context must be one of: {valid_domains}')
        return v


class VoiceResponseEnhancement(BaseModel):
    """Enhancement parameters for voice responses"""
    
    include_context_suggestions: bool = True
    include_data_lineage: bool = True
    include_quick_actions: bool = True
    voice_optimized_formatting: bool = True
    enable_rag_enhancement: bool = True
    max_response_length: int = 500


class VoiceEnhancedQueryResponse(BaseModel):
    """Enhanced response for voice-transcribed queries"""
    
    # Original query processing results
    original_response: Dict[str, Any]
    
    # Voice-specific enhancements
    voice_optimizations: Dict[str, Any]
    
    # Context enhancements
    rag_enhanced_context: Optional[List[str]] = None
    domain_suggestions: Optional[List[str]] = None
    related_queries: Optional[List[str]] = None
    
    # Voice consumption optimizations
    voice_formatted_summary: str
    key_metrics_extracted: Optional[List[Dict[str, Any]]] = None
    action_items: Optional[List[str]] = None
    
    # Metadata
    processing_time_ms: float
    confidence_score: float
    voice_specific_tags: Optional[List[str]] = None


class VoiceQueryContext(BaseModel):
    """Context information for voice query processing"""
    
    session_history: Optional[List[Dict[str, Any]]] = None
    previous_domain: Optional[str] = None
    user_preferences: Optional[Dict[str, Any]] = None
    voice_patterns: Optional[Dict[str, Any]] = None
    context_confidence: float = 1.0


class VoiceQueryPreprocessor:
    """Preprocessor for voice-transcribed text"""
    
    @staticmethod
    def preprocess_voice_text(text: str, domain_context: Optional[str] = None) -> Dict[str, Any]:
        """Preprocess voice-transcribed text for better query processing"""
        
        # Clean and normalize text
        cleaned_text = VoiceQueryPreprocessor._clean_transcription(text)
        
        # Extract domain-specific terms
        domain_terms = VoiceQueryPreprocessor._extract_domain_terms(cleaned_text, domain_context)
        
        # Identify query intent
        intent = VoiceQueryPreprocessor._identify_intent(cleaned_text)
        
        # Extract key metrics and parameters
        metrics = VoiceQueryPreprocessor._extract_metrics(cleaned_text)
        
        return {
            'original_text': text,
            'cleaned_text': cleaned_text,
            'domain_terms': domain_terms,
            'intent': intent,
            'extracted_metrics': metrics,
            'preprocessing_timestamp': datetime.now()
        }
    
    @staticmethod
    def _clean_transcription(text: str) -> str:
        """Clean and normalize transcribed text"""
        # Remove common transcription artifacts
        cleaned = text.lower().strip()
        
        # Remove filler words common in speech
        filler_words = ['eh', 'um', 'uh', 'like', 'so', 'well']
        for word in filler_words:
            cleaned = cleaned.replace(f' {word} ', ' ')
        
        # Normalize numbers and units
        number_mappings = {
            'satu': '1', 'dua': '2', 'tiga': '3', 'empat': '4', 'lima': '5',
            'enam': '6', 'tujuh': '7', 'delapan': '8', 'sembilan': '9', 'sepuluh': '10'
        }
        
        for indonesian, numeral in number_mappings.items():
            cleaned = cleaned.replace(indonesian, numeral)
        
        return cleaned
    
    @staticmethod
    def _extract_domain_terms(text: str, domain_context: Optional[str] = None) -> List[str]:
        """Extract domain-specific terms from text"""
        
        # Define domain-specific term mappings
        domain_terms = {
            'financial': ['revenue', 'cost', 'profit', 'margin', 'budget', 'expense', 'roi'],
            'operational': ['production', 'yield', 'efficiency', 'output', 'capacity', 'utilization'],
            'production': ['tonnage', 'hectare', 'crop', 'harvest', 'plantation', 'mill'],
            'analytics': ['trend', 'analysis', 'comparison', 'forecast', 'prediction', 'insight']
        }
        
        terms = []
        search_text = text.lower()
        
        # Extract terms based on domain context
        if domain_context and domain_context in domain_terms:
            terms.extend([term for term in domain_terms[domain_context] if term in search_text])
        else:
            # Extract all relevant terms across domains
            for domain, term_list in domain_terms.items():
                terms.extend([term for term in term_list if term in search_text])
        
        return list(set(terms))  # Remove duplicates
    
    @staticmethod
    def _identify_intent(text: str) -> str:
        """Identify the intent of the voice query"""
        
        intent_patterns = {
            'summary': ['show', 'display', 'summary', 'overview', 'tampilkan'],
            'comparison': ['compare', 'vs', 'versus', 'bandingkan', 'dibanding'],
            'trend': ['trend', 'growth', 'decline', 'perkembangan', 'tren'],
            'detail': ['detail', 'breakdown', 'detail', 'rincian'],
            'alert': ['alert', 'warning', 'issue', 'peringatan', 'masalah'],
            'forecast': ['predict', 'forecast', 'project', 'prediksi', 'proyeksi']
        }
        
        for intent, patterns in intent_patterns.items():
            if any(pattern in text for pattern in patterns):
                return intent
        
        return 'general'
    
    @staticmethod
    def _extract_metrics(text: str) -> List[Dict[str, Any]]:
        """Extract numerical metrics and their units from text"""
        import re
        
        metrics = []
        
        # Pattern for number + unit
        pattern = r'(\d+(?:\.\d+)?)\s*(ton|kg|ha|hectare|percent|%|rupiah|usd|month|day|year)'
        matches = re.findall(pattern, text.lower())
        
        for value, unit in matches:
            metrics.append({
                'value': float(value),
                'unit': unit,
                'extracted_text': f"{value} {unit}"
            })
        
        return metrics


class VoiceResponseFormatter:
    """Formatter for voice-optimized responses"""
    
    @staticmethod
    def format_for_voice(response_data: Dict[str, Any], enhancement: VoiceResponseEnhancement) -> VoiceEnhancedQueryResponse:
        """Format response data for voice consumption"""
        
        # Extract key information for voice
        voice_summary = VoiceResponseFormatter._create_voice_summary(response_data)
        key_metrics = VoiceResponseFormatter._extract_key_metrics(response_data)
        action_items = VoiceResponseFormatter._extract_action_items(response_data)
        
        # Voice-specific optimizations
        voice_optimizations = {
            'readable_format': True,
            'concise_language': True,
            'number_spoken_form': VoiceResponseFormatter._convert_numbers_to_spoken_form(voice_summary),
            'suitable_for_tts': True
        }
        
        return VoiceEnhancedQueryResponse(
            original_response=response_data,
            voice_optimizations=voice_optimizations,
            voice_formatted_summary=voice_summary,
            key_metrics_extracted=key_metrics,
            action_items=action_items,
            processing_time_ms=0.0,  # Will be set by caller
            confidence_score=0.9,    # Will be calculated by caller
            voice_specific_tags=['voice_optimized', 'tts_ready']
        )
    
    @staticmethod
    def _create_voice_summary(response_data: Dict[str, Any]) -> str:
        """Create a voice-optimized summary from response data"""
        
        # Extract summary parts from the response
        if 'summary_parts' in response_data:
            summary_parts = response_data['summary_parts']
            voice_text = []
            
            for part in summary_parts:
                if part.get('type') == 'text':
                    voice_text.append(part.get('value', ''))
                elif part.get('type') == 'metric':
                    value = part.get('value', '')
                    unit = part.get('unit', '')
                    change = part.get('change', '')
                    
                    metric_text = f"{value} {unit}".strip()
                    if change:
                        change_text = "naik" if change == 'increase' else "turun"
                        metric_text += f", {change_text}"
                    
                    voice_text.append(metric_text)
            
            return ' '.join(voice_text)
        
        # Fallback: create summary from other fields
        return str(response_data.get('response', 'Response processed successfully'))
    
    @staticmethod
    def _extract_key_metrics(response_data: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Extract key metrics suitable for voice consumption"""
        
        metrics = []
        
        if 'contextData' in response_data:
            context_data = response_data['contextData']
            
            if 'kpi' in context_data:
                kpi = context_data['kpi']
                metrics.append({
                    'title': kpi.get('title', ''),
                    'value': kpi.get('value', ''),
                    'change': kpi.get('variance', ''),
                    'change_type': kpi.get('varianceType', '')
                })
            
            elif 'kpis' in context_data:
                for kpi in context_data['kpis']:
                    metrics.append({
                        'title': kpi.get('title', ''),
                        'value': kpi.get('value', ''),
                        'change': kpi.get('variance', ''),
                        'change_type': kpi.get('varianceType', '')
                    })
        
        return metrics
    
    @staticmethod
    def _extract_action_items(response_data: Dict[str, Any]) -> List[str]:
        """Extract action items from response data"""
        
        if 'quickActions' in response_data:
            return response_data['quickActions']
        
        return []
    
    @staticmethod
    def _convert_numbers_to_spoken_form(text: str) -> str:
        """Convert numbers to spoken form for better TTS"""
        
        number_mappings = {
            '1': 'satu', '2': 'dua', '3': 'tiga', '4': 'empat', '5': 'lima',
            '6': 'enam', '7': 'tujuh', '8': 'delapan', '9': 'sembilan', '10': 'sepuluh',
            '15': 'lima belas', '20': 'dua puluh', '25': 'dua puluh lima', '30': 'tiga puluh'
        }
        
        spoken_text = text
        for numeral, spoken in number_mappings.items():
            spoken_text = spoken_text.replace(numeral, spoken)
        
        return spoken_text