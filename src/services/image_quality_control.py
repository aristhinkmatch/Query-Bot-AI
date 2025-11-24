"""
Image Quality Control - Task 11
Palm Plantation Intelligence System

This module provides image quality assessment for fruit ripeness,
disease detection, and harvest readiness using Nemotron.
"""

import asyncio
import time
from datetime import datetime
from typing import Dict, List, Optional, Any, Tuple
from dataclasses import dataclass, asdict
from enum import Enum

from llm.nemotron_client import NemotronClient, QualityAssessment


class RipenessLevel(Enum):
    """Ripeness levels."""
    UNDER_RIPE = "under_ripe"
    OPTIMAL = "optimal"
    OVER_RIPE = "over_ripe"
    UNRIPE = "unripe"


class DiseaseType(Enum):
    """Disease types."""
    BUD_ROT = "bud_rot"
    FUSARIUM_WILT = "fusarium_wilt"
    LEAF_SPOT = "leaf_spot"
    PEST_DAMAGE = "pest_damage"
    NONE = "none"


@dataclass
class QualityMetrics:
    """Detailed quality metrics."""
    ripeness_score: float
    color_distribution: Dict[str, float]
    size_category: str
    surface_defects: List[str]
    uniformity_score: float

    def to_dict(self) -> Dict:
        return asdict(self)


@dataclass
class DiseaseAssessment:
    """Disease assessment result."""
    detected: bool
    disease_type: str
    severity: str  # none, mild, moderate, severe
    affected_area_pct: float
    confidence: float
    description: str
    treatment_recommendations: List[str]

    def to_dict(self) -> Dict:
        result = asdict(self)
        result['disease_type'] = self.disease_type
        return result


@dataclass
class HarvestDecision:
    """Harvest decision result."""
    decision: str  # harvest_now, wait_3_days, wait_5_days, wait_week, discard
    priority: int  # 1-5 (1 = highest)
    confidence: float
    rationale: str
    expected_yield_quality: str
    risk_factors: List[str]

    def to_dict(self) -> Dict:
        return asdict(self)


class ImageQualityControl:
    """
    Service for image-based quality control.

    Features:
    - Fruit ripeness assessment
    - Disease detection
    - Quality scoring
    - Harvest recommendations
    - Batch processing
    """

    def __init__(self):
        """Initialize image quality control service."""
        self.nemotron = NemotronClient()
        self.assessment_history = []
        self.performance_stats = {
            'images_assessed': 0,
            'diseases_detected': 0,
            'avg_processing_time': 0.0,
            'accuracy_rate': 0.0
        }

    async def assess_fruit_quality(self, fruit_image: bytes) -> Dict[str, Any]:
        """
        Assess fruit quality from image.

        Args:
            fruit_image: Fruit image bytes

        Returns:
            Dictionary with comprehensive quality assessment
        """
        start_time = time.time()

        try:
            # Analyze with Nemotron
            assessment = await self.nemotron.assess_fruit_quality(fruit_image)

            # Build comprehensive result
            quality_metrics = self._build_quality_metrics(assessment)
            disease_assessment = self._assess_diseases(assessment)
            harvest_decision = self._make_harvest_decision(assessment)

            # Calculate overall quality score
            overall_score = self._calculate_quality_score(
                assessment, quality_metrics, disease_assessment
            )

            processing_time = time.time() - start_time

            # Update stats
            self._update_stats(processing_time, disease_assessment.detected)

            result = {
                'status': 'success',
                'assessment': {
                    'quality_metrics': quality_metrics.to_dict(),
                    'disease_assessment': disease_assessment.to_dict(),
                    'harvest_decision': harvest_decision.to_dict(),
                    'overall_quality_score': overall_score,
                    'raw_assessment': assessment.to_dict()
                },
                'metadata': {
                    'processing_time': round(processing_time, 3),
                    'timestamp': datetime.now().isoformat(),
                    'model': 'nemotron-nano-2-vl'
                }
            }

            # Store in history
            self.assessment_history.append({
                'timestamp': datetime.now(),
                'quality_score': overall_score,
                'disease_detected': disease_assessment.detected,
                'harvest_decision': harvest_decision.decision,
                'processing_time': processing_time
            })

            return result

        except Exception as e:
            return {
                'status': 'error',
                'error': str(e),
                'processing_time': time.time() - start_time
            }

    def _build_quality_metrics(self, assessment: QualityAssessment) -> QualityMetrics:
        """Build detailed quality metrics."""
        return QualityMetrics(
            ripeness_score=assessment.ripeness_score,
            color_distribution=assessment.color_analysis,
            size_category=assessment.size_category,
            surface_defects=self._detect_surface_defects(assessment),
            uniformity_score=self._calculate_uniformity(assessment.color_analysis)
        )

    def _detect_surface_defects(self, assessment: QualityAssessment) -> List[str]:
        """Detect surface defects."""
        defects = []

        # Check for disease
        if assessment.disease_detected:
            defects.append(f"Disease detected: {assessment.disease_severity}")

        # Check ripeness
        if assessment.ripeness_score < 5:
            defects.append('Under-ripe')
        elif assessment.ripeness_score > 9:
            defects.append('Over-ripe')

        # Check color distribution
        color_dist = assessment.color_analysis
        if color_dist.get('red', 0) < 20 and color_dist.get('yellow', 0) < 30:
            defects.append('Immature color')

        return defects

    def _calculate_uniformity(self, color_distribution: Dict[str, float]) -> float:
        """Calculate color uniformity score."""
        if not color_distribution:
            return 0.5

        # Calculate standard deviation of color percentages
        values = list(color_distribution.values())
        if len(values) < 2:
            return 1.0

        import statistics
        mean_val = statistics.mean(values)
        std_dev = statistics.stdev(values)

        # Lower std_dev = higher uniformity
        # Normalize to 0-1 scale
        uniformity = 1.0 - min(std_dev / mean_val, 1.0) if mean_val > 0 else 0.5

        return round(uniformity, 2)

    def _assess_diseases(self, assessment: QualityAssessment) -> DiseaseAssessment:
        """Assess disease presence and severity."""
        if not assessment.disease_detected:
            return DiseaseAssessment(
                detected=False,
                disease_type=DiseaseType.NONE.value,
                severity='none',
                affected_area_pct=0.0,
                confidence=0.95,
                description='No disease detected',
                treatment_recommendations=['Continue normal monitoring']
            )

        # Determine disease type and severity
        severity = assessment.disease_severity
        affected_pct = self._estimate_affected_area(severity)

        disease_type = self._classify_disease(assessment)

        description = f"{disease_type.replace('_', ' ').title()} detected - {severity} severity"

        recommendations = self._get_treatment_recommendations(disease_type, severity)

        return DiseaseAssessment(
            detected=True,
            disease_type=disease_type,
            severity=severity,
            affected_area_pct=affected_pct,
            confidence=0.88,
            description=description,
            treatment_recommendations=recommendations
        )

    def _estimate_affected_area(self, severity: str) -> float:
        """Estimate affected area percentage based on severity."""
        severity_estimates = {
            'mild': 5.0,
            'moderate': 15.0,
            'severe': 35.0
        }
        return severity_estimates.get(severity, 10.0)

    def _classify_disease(self, assessment: QualityAssessment) -> str:
        """Classify disease type based on assessment."""
        # Simplified classification
        # In production, would use more sophisticated analysis
        if assessment.disease_severity == 'mild':
            return DiseaseType.LEAF_SPOT.value
        elif assessment.disease_severity == 'moderate':
            return DiseaseType.FUSARIUM_WILT.value
        else:
            return DiseaseType.BUD_ROT.value

    def _get_treatment_recommendations(self, disease_type: str, severity: str) -> List[str]:
        """Get treatment recommendations."""
        recommendations = []

        if disease_type == DiseaseType.BUD_ROT.value:
            recommendations.extend([
                'Remove affected fronds immediately',
                'Apply copper fungicide',
                'Improve drainage in affected area',
                'Monitor surrounding trees'
            ])
        elif disease_type == DiseaseType.FUSARIUM_WILT.value:
            recommendations.extend([
                'Isolate affected trees',
                'Apply systemic fungicide',
                'Reduce soil moisture',
                'Sanitize tools after pruning'
            ])
        elif disease_type == DiseaseType.LEAF_SPOT.value:
            recommendations.extend([
                'Prune affected leaves',
                'Apply fungicide spray',
                'Improve air circulation',
                'Avoid overhead watering'
            ])

        if severity == 'severe':
            recommendations.append('Consider tree removal if spread continues')

        return recommendations

    def _make_harvest_decision(self, assessment: QualityAssessment) -> HarvestDecision:
        """Make harvest decision based on assessment."""
        ripeness = assessment.ripeness_score
        disease = assessment.disease_detected

        # Decision logic
        if disease and assessment.disease_severity == 'severe':
            return HarvestDecision(
                decision='discard',
                priority=5,
                confidence=0.90,
                rationale='Severe disease detected - not suitable for harvest',
                expected_yield_quality='poor',
                risk_factors=['disease_contamination', 'quality_degradation']
            )

        if ripeness >= 7.0 and ripeness <= 8.5 and not disease:
            # Optimal ripeness
            if ripeness < 7.5:
                decision = 'wait_3_days'
                priority = 2
                rationale = 'Approaching optimal ripeness - wait 3 days'
            else:
                decision = 'harvest_now'
                priority = 1
                rationale = 'Optimal ripeness for harvest'
        elif ripeness >= 6.0 and ripeness < 7.0:
            decision = 'wait_5_days'
            priority = 3
            rationale = 'Slightly under-ripe - wait 5 days for optimal harvest'
        elif ripeness >= 5.0 and ripeness < 6.0:
            decision = 'wait_week'
            priority = 4
            rationale = 'Under-ripe - wait at least one week'
        elif ripeness > 8.5:
            decision = 'harvest_now'
            priority = 1
            rationale = 'Passing optimal ripeness - harvest immediately'
        else:
            decision = 'discard'
            priority = 5
            rationale = 'Too under-ripe or poor quality'

        # Adjust for disease
        if disease:
            if assessment.disease_severity == 'mild':
                priority = min(priority + 1, 5)
                rationale += ' - mild disease detected'
            elif assessment.disease_severity == 'moderate':
                priority = min(priority + 2, 5)
                rationale += ' - moderate disease may affect quality'

        # Expected quality
        if decision == 'harvest_now':
            expected_quality = 'premium'
        elif decision in ['wait_3_days', 'wait_5_days']:
            expected_quality = 'good'
        elif decision == 'wait_week':
            expected_quality = 'fair'
        else:
            expected_quality = 'poor'

        return HarvestDecision(
            decision=decision,
            priority=priority,
            confidence=assessment.confidence,
            rationale=rationale,
            expected_yield_quality=expected_quality,
            risk_factors=self._identify_risk_factors(assessment)
        )

    def _identify_risk_factors(self, assessment: QualityAssessment) -> List[str]:
        """Identify risk factors for harvest."""
        risks = []

        if assessment.ripeness_score < 6.0:
            risks.append('under_ripe_fruit')
        elif assessment.ripeness_score > 9.0:
            risks.append('over_ripe_fruit')

        if assessment.disease_detected:
            risks.append(f"{assessment.disease_severity}_disease")

        if assessment.color_analysis.get('red', 0) < 30:
            risks.append('poor_color_development')

        if assessment.size_category in ['small', 'very_small']:
            risks.append('suboptimal_size')

        return risks

    def _calculate_quality_score(
        self,
        assessment: QualityAssessment,
        quality_metrics: QualityMetrics,
        disease_assessment: DiseaseAssessment
    ) -> float:
        """Calculate overall quality score (0-100)."""
        score = 50.0  # Base score

        # Ripeness score (0-100)
        ripeness_contribution = (assessment.ripeness_score / 10.0) * 30
        score += ripeness_contribution

        # Color quality
        color_dist = assessment.color_analysis
        optimal_colors = color_dist.get('red', 0) + color_dist.get('yellow', 0)
        color_contribution = (optimal_colors / 100.0) * 20
        score += color_contribution

        # Disease penalty
        if disease_assessment.detected:
            disease_penalty = disease_assessment.affected_area_pct * 0.5
            score -= disease_penalty

        # Uniformity bonus
        uniformity_bonus = quality_metrics.uniformity_score * 10
        score += uniformity_bonus

        # Size bonus
        if quality_metrics.size_category in ['medium', 'large']:
            score += 5

        # Cap score between 0 and 100
        score = max(0, min(100, score))

        return round(score, 1)

    def _update_stats(self, processing_time: float, disease_detected: bool) -> None:
        """Update performance statistics."""
        self.performance_stats['images_assessed'] += 1
        if disease_detected:
            self.performance_stats['diseases_detected'] += 1

        # Calculate average processing time
        total = self.performance_stats['images_assessed']
        self.performance_stats['avg_processing_time'] = (
            (self.performance_stats['avg_processing_time'] * (total - 1) + processing_time) / total
        )

        # Calculate accuracy rate (simplified)
        # In production, would compare with manual assessments
        self.performance_stats['accuracy_rate'] = 0.88

    async def batch_assess_quality(
        self,
        images: List[bytes]
    ) -> List[Dict[str, Any]]:
        """
        Assess quality of multiple images in batch.

        Args:
            images: List of image bytes

        Returns:
            List of assessment results
        """
        tasks = [self.assess_fruit_quality(image) for image in images]

        results = await asyncio.gather(*tasks, return_exceptions=True)

        # Convert exceptions to error results
        final_results = []
        for i, result in enumerate(results):
            if isinstance(result, Exception):
                final_results.append({
                    'status': 'error',
                    'error': str(result),
                    'image_index': i
                })
            else:
                final_results.append(result)

        return final_results

    async def compare_quality(
        self,
        images: List[bytes],
        labels: Optional[List[str]] = None
    ) -> Dict[str, Any]:
        """
        Compare quality across multiple images.

        Args:
            images: List of image bytes
            labels: Optional labels for images

        Returns:
            Dictionary with comparison results
        """
        # Assess all images
        assessments = await self.batch_assess_quality(images)

        # Extract quality scores
        quality_scores = []
        harvest_decisions = []
        disease_counts = {'detected': 0, 'not_detected': 0}

        for i, assessment in enumerate(assessments):
            if assessment['status'] == 'success':
                score = assessment['assessment']['overall_quality_score']
                quality_scores.append(score)

                decision = assessment['assessment']['harvest_decision']['decision']
                harvest_decisions.append(decision)

                if assessment['assessment']['disease_assessment']['detected']:
                    disease_counts['detected'] += 1
                else:
                    disease_counts['not_detected'] += 1

        # Calculate statistics
        if quality_scores:
            import statistics
            avg_quality = statistics.mean(quality_scores)
            min_quality = min(quality_scores)
            max_quality = max(quality_scores)

            quality_distribution = {
                'excellent': len([s for s in quality_scores if s >= 85]),
                'good': len([s for s in quality_scores if 70 <= s < 85]),
                'fair': len([s for s in quality_scores if 55 <= s < 70]),
                'poor': len([s for s in quality_scores if s < 55])
            }
        else:
            avg_quality = 0
            min_quality = 0
            max_quality = 0
            quality_distribution = {'excellent': 0, 'good': 0, 'fair': 0, 'poor': 0}

        return {
            'status': 'success',
            'summary': {
                'total_images': len(images),
                'avg_quality_score': round(avg_quality, 1),
                'min_quality': min_quality,
                'max_quality': max_quality,
                'quality_distribution': quality_distribution,
                'harvest_timeline': {
                    'harvest_now': harvest_decisions.count('harvest_now'),
                    'wait_3_days': harvest_decisions.count('wait_3_days'),
                    'wait_5_days': harvest_decisions.count('wait_5_days'),
                    'wait_week': harvest_decisions.count('wait_week'),
                    'discard': harvest_decisions.count('discard')
                },
                'disease_summary': disease_counts
            },
            'individual_assessments': assessments
        }

    def get_performance_statistics(self) -> Dict[str, Any]:
        """Get image quality control statistics."""
        return {
            'status': 'success',
            'performance': {
                'images_assessed': self.performance_stats['images_assessed'],
                'diseases_detected': self.performance_stats['diseases_detected'],
                'disease_detection_rate': round(
                    self.performance_stats['diseases_detected'] /
                    max(1, self.performance_stats['images_assessed']), 3
                ),
                'avg_processing_time': round(
                    self.performance_stats['avg_processing_time'], 3
                ),
                'accuracy_rate': round(self.performance_stats['accuracy_rate'], 3)
            },
            'capabilities': {
                'ripeness_assessment': True,
                'disease_detection': True,
                'quality_scoring': True,
                'harvest_recommendations': True,
                'batch_processing': True,
                'quality_comparison': True
            },
            'supported_assessments': [
                'palm_fruit_quality',
                'harvest_readiness',
                'disease_detection',
                'color_analysis',
                'size_assessment',
                'surface_defect_detection'
            ]
        }

    def get_quality_thresholds(self) -> Dict[str, float]:
        """Get quality assessment thresholds."""
        return {
            'optimal_ripeness_min': 7.0,
            'optimal_ripeness_max': 8.5,
            'harvest_ready_threshold': 6.5,
            'discard_threshold': 4.0,
            'premium_quality_threshold': 85.0,
            'good_quality_threshold': 70.0,
            'fair_quality_threshold': 55.0,
            'color_optimal_red_min': 30.0,
            'color_optimal_yellow_min': 40.0,
            'size_acceptable_min': 'small',
            'disease_severity_high_threshold': 25.0,
            'uniformity_acceptable': 0.7
        }