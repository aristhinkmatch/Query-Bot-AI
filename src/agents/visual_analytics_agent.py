"""
Visual Analytics Agent - Task 11
Palm Plantation Intelligence System

This module provides a conversational interface for visual analytics,
chart analysis, and image understanding using Nemotron.
"""

import asyncio
import time
from datetime import datetime
from typing import Dict, List, Optional, Any
from sqlalchemy.orm import Session

from services.chart_analyzer import ChartAnalyzer
from services.image_quality_control import ImageQualityControl
from llm.nemotron_client import NemotronClient


class VisualAnalyticsAgent:
    """
    Conversational agent for visual analytics.

    Provides natural language interface for:
    - Chart analysis and trend extraction
    - Image quality assessment
    - Visual data insights
    - Visual question answering
    """

    def __init__(self, db: Optional[Session] = None):
        """
        Initialize visual analytics agent.

        Args:
            db: Optional database session
        """
        self.db = db
        self.nemotron = NemotronClient()
        self.chart_analyzer = ChartAnalyzer()
        self.image_qc = ImageQualityControl()
        self.query_history = []

    async def analyze_chart(
        self,
        chart_image: bytes,
        chart_type: Optional[str] = None,
        natural_language_query: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Analyze production chart with optional natural language query.

        Args:
            chart_image: Chart image bytes
            chart_type: Optional chart type
            natural_language_query: Optional natural language question

        Returns:
            Dictionary with analysis results
        """
        start_time = time.time()

        try:
            # Analyze chart with automated analysis
            analysis_result = await self.chart_analyzer.analyze_production_chart(
                chart_image, chart_type
            )

            if analysis_result['status'] != 'success':
                return analysis_result

            # If natural language query provided, use Nemotron for VQA
            vqa_result = None
            if natural_language_query:
                vqa_result = await self._answer_visual_question(
                    chart_image, natural_language_query
                )

            response_time = time.time() - start_time

            # Build comprehensive response
            result = {
                'status': 'success',
                'query': natural_language_query,
                'chart_analysis': analysis_result['chart_analysis'],
                'visual_qa': vqa_result,
                'metadata': {
                    'chart_type': chart_type or 'production_chart',
                    'processing_time': round(response_time, 3),
                    'timestamp': datetime.now().isoformat(),
                    'agent': 'visual_analytics_agent'
                }
            }

            # Store in history
            self.query_history.append({
                'timestamp': datetime.now(),
                'query_type': 'chart_analysis',
                'has_vqa': vqa_result is not None,
                'processing_time': response_time
            })

            return result

        except Exception as e:
            return {
                'status': 'error',
                'error': str(e),
                'processing_time': time.time() - start_time
            }

    async def _answer_visual_question(
        self,
        chart_image: bytes,
        question: str
    ) -> Optional[Dict[str, Any]]:
        """Answer natural language question about image."""
        try:
            # Use Nemotron for visual question answering
            vqa_result = await self.nemotron.analyze_image(
                chart_image,
                f"Question: {question}\n\nProvide a detailed, accurate answer based on the chart/image."
            )

            return {
                'question': question,
                'answer': vqa_result.extracted_data.get('answer', 'No answer available'),
                'confidence': vqa_result.confidence,
                'insights': vqa_result.insights
            }

        except Exception as e:
            return {
                'error': str(e),
                'question': question
            }

    async def assess_fruit_quality(
        self,
        fruit_image: bytes,
        include_recommendations: bool = True
    ) -> Dict[str, Any]:
        """
        Assess fruit quality from image.

        Args:
            fruit_image: Fruit image bytes
            include_recommendations: Whether to include recommendations

        Returns:
            Dictionary with quality assessment
        """
        start_time = time.time()

        try:
            # Assess quality
            assessment_result = await self.image_qc.assess_fruit_quality(fruit_image)

            if assessment_result['status'] != 'success':
                return assessment_result

            # Generate actionable insights
            insights = self._generate_quality_insights(assessment_result)

            response_time = time.time() - start_time

            result = {
                'status': 'success',
                'assessment': assessment_result['assessment'],
                'insights': insights,
                'recommendations': assessment_result['assessment']['harvest_decision']['rationale'] if include_recommendations else None,
                'metadata': {
                    'processing_time': round(response_time, 3),
                    'timestamp': datetime.now().isoformat(),
                    'agent': 'visual_analytics_agent'
                }
            }

            # Store in history
            self.query_history.append({
                'timestamp': datetime.now(),
                'query_type': 'quality_assessment',
                'quality_score': assessment_result['assessment']['overall_quality_score'],
                'processing_time': response_time
            })

            return result

        except Exception as e:
            return {
                'status': 'error',
                'error': str(e),
                'processing_time': time.time() - start_time
            }

    def _generate_quality_insights(self, assessment_result: Dict[str, Any]) -> List[str]:
        """Generate actionable quality insights."""
        insights = []

        assessment = assessment_result['assessment']
        quality_score = assessment['overall_quality_score']
        harvest_decision = assessment['harvest_decision']

        # Quality level insight
        if quality_score >= 85:
            insights.append("Excellent quality - premium grade fruit")
        elif quality_score >= 70:
            insights.append("Good quality - suitable for harvest")
        elif quality_score >= 55:
            insights.append("Fair quality - monitor closely")
        else:
            insights.append("Poor quality - consider discarding")

        # Harvest timing
        if harvest_decision['decision'] == 'harvest_now':
            insights.append("Optimal harvest window - proceed immediately")
        elif harvest_decision['decision'] == 'wait_3_days':
            insights.append("Harvest in 3 days for optimal quality")
        elif harvest_decision['decision'] == 'wait_5_days':
            insights.append("Harvest in 5 days - currently under-ripe")
        else:
            insights.append("Not ready for harvest - wait longer")

        # Disease insights
        if assessment['disease_assessment']['detected']:
            severity = assessment['disease_assessment']['severity']
            insights.append(f"Disease detected ({severity}) - apply treatment")

        # Color development
        color_dist = assessment['quality_metrics']['color_distribution']
        if color_dist.get('red', 0) >= 30 and color_dist.get('yellow', 0) >= 40:
            insights.append("Good color development - harvest ready")
        else:
            insights.append("Color development incomplete - wait for ripening")

        return insights

    async def process_visual_query(
        self,
        image_data: bytes,
        query: str
    ) -> Dict[str, Any]:
        """
        Process natural language query about visual data.

        Args:
            image_data: Image bytes
            query: Natural language query

        Returns:
            Dictionary with query results
        """
        start_time = time.time()

        try:
            # Classify query type
            query_type = self._classify_visual_query(query)

            # Route to appropriate handler
            if query_type == 'chart':
                result = await self.analyze_chart(
                    image_data,
                    natural_language_query=query
                )
            elif query_type == 'quality':
                result = await self.assess_fruit_quality(image_data)
                result['query'] = query
            else:
                # General image analysis
                result = await self._analyze_general_image(image_data, query)

            response_time = time.time() - start_time
            result['metadata']['response_time'] = round(response_time, 3)
            result['metadata']['query_type'] = query_type

            return result

        except Exception as e:
            return {
                'status': 'error',
                'error': str(e),
                'query': query,
                'processing_time': time.time() - start_time
            }

    def _classify_visual_query(self, query: str) -> str:
        """Classify visual query type."""
        query_lower = query.lower()

        if any(word in query_lower for word in ['chart', 'graph', 'trend', 'production', 'yield']):
            return 'chart'
        elif any(word in query_lower for word in ['quality', 'ripeness', 'fruit', 'harvest']):
            return 'quality'
        elif any(word in query_lower for word in ['document', 'text', 'ocr', 'report']):
            return 'document'
        else:
            return 'general'

    async def _analyze_general_image(
        self,
        image_data: bytes,
        query: str
    ) -> Dict[str, Any]:
        """Analyze general image."""
        start_time = time.time()

        # Use Nemotron for general image analysis
        result = await self.nemotron.analyze_image(
            image_data,
            query
        )

        return {
            'status': 'success',
            'analysis': {
                'content_type': result.content_type,
                'extracted_data': result.extracted_data,
                'insights': result.insights,
                'confidence': result.confidence
            },
            'metadata': {
                'processing_time': time.time() - start_time,
                'timestamp': datetime.now().isoformat(),
                'agent': 'visual_analytics_agent'
            }
        }

    async def compare_charts(
        self,
        charts: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """
        Compare multiple charts.

        Args:
            charts: List of chart dictionaries with 'image' and 'label' keys

        Returns:
            Dictionary with comparison results
        """
        start_time = time.time()

        try:
            # Analyze each chart
            analyses = []
            for i, chart in enumerate(charts):
                result = await self.analyze_production_chart(
                    chart['image'],
                    chart.get('type'),
                    chart.get('query')
                )
                analyses.append({
                    'label': chart.get('label', f'Chart {i+1}'),
                    'analysis': result
                })

            # Compare metrics
            comparison = self._compare_chart_analyses(analyses)

            response_time = time.time() - start_time

            return {
                'status': 'success',
                'comparison': comparison,
                'individual_analyses': analyses,
                'metadata': {
                    'chart_count': len(charts),
                    'processing_time': round(response_time, 3),
                    'timestamp': datetime.now().isoformat()
                }
            }

        except Exception as e:
            return {
                'status': 'error',
                'error': str(e),
                'processing_time': time.time() - start_time
            }

    async def analyze_production_chart(
        self,
        chart_image: bytes,
        chart_type: Optional[str] = None,
        natural_language_query: Optional[str] = None
    ) -> Dict[str, Any]:
        """Analyze production chart (alias for analyze_chart)."""
        return await self.analyze_chart(
            chart_image, chart_type, natural_language_query
        )

    def _compare_chart_analyses(self, analyses: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Compare multiple chart analyses."""
        if not analyses:
            return {}

        # Extract metrics for comparison
        metrics_comparison = {}
        trend_comparison = {}
        anomaly_comparison = {}

        for analysis in analyses:
            label = analysis['label']
            chart_data = analysis['analysis']['chart_analysis']

            # Extract key metrics
            metrics_comparison[label] = {
                'metric': chart_data['metrics']['metric_name'],
                'trend': chart_data['trend_analysis']['direction'],
                'change_pct': chart_data['trend_analysis']['change_pct'],
                'confidence': chart_data['confidence_score']
            }

            trend_comparison[label] = chart_data['trend_analysis']

            anomaly_comparison[label] = chart_data['anomaly_detection']

        # Identify best and worst performers
        best_performer = max(
            analyses,
            key=lambda x: x['analysis']['chart_analysis']['confidence_score']
        )

        # Summary insights
        insights = [
            f"Compared {len(analyses)} charts",
            f"Best performer: {best_performer['label']} (confidence: {best_performer['analysis']['chart_analysis']['confidence_score']:.2%})",
            "All charts show different trends - investigate variations"
        ]

        return {
            'metrics_comparison': metrics_comparison,
            'trend_comparison': trend_comparison,
            'anomaly_comparison': anomaly_comparison,
            'insights': insights,
            'best_performer': {
                'label': best_performer['label'],
                'confidence': best_performer['analysis']['chart_analysis']['confidence_score']
            }
        }

    def get_query_statistics(self) -> Dict[str, Any]:
        """Get visual analytics query statistics."""
        if not self.query_history:
            return {
                'status': 'no_data',
                'message': 'No queries processed yet'
            }

        # Calculate statistics
        total_queries = len(self.query_history)
        avg_time = sum(q['processing_time'] for q in self.query_history) / total_queries

        query_types = {}
        for q in self.query_history:
            query_type = q.get('query_type', 'unknown')
            query_types[query_type] = query_types.get(query_type, 0) + 1

        return {
            'status': 'success',
            'statistics': {
                'total_queries': total_queries,
                'avg_processing_time': round(avg_time, 3),
                'query_types': query_types,
                'queries_with_vqa': sum(1 for q in self.query_history if q.get('has_vqa', False))
            },
            'recent_activity': self.query_history[-10:] if len(self.query_history) > 10 else self.query_history
        }

    def get_supported_capabilities(self) -> Dict[str, Any]:
        """Get supported visual analytics capabilities."""
        return {
            'status': 'success',
            'capabilities': {
                'chart_analysis': {
                    'supported_types': [
                        'production_chart',
                        'tbs_chart',
                        'cpo_yield_chart',
                        'pk_yield_chart',
                        'budget_chart',
                        'efficiency_chart'
                    ],
                    'features': [
                        'trend_extraction',
                        'anomaly_detection',
                        'data_point_extraction',
                        'insight_generation',
                        'chart_comparison'
                    ]
                },
                'image_quality_control': {
                    'supported_assessments': [
                        'fruit_ripeness',
                        'disease_detection',
                        'quality_scoring',
                        'harvest_recommendations',
                        'color_analysis'
                    ],
                    'features': [
                        'batch_processing',
                        'quality_comparison',
                        'harvest_timing',
                        'treatment_recommendations'
                    ]
                },
                'visual_qa': {
                    'features': [
                        'natural_language_questions',
                        'chart_interpretation',
                        'visual_insights',
                        'multi_image_comparison'
                    ]
                }
            },
            'processing_stats': self.get_query_statistics(),
            'supported_formats': {
                'input_images': ['PNG', 'JPEG', 'BMP', 'TIFF'],
                'input_charts': ['PNG', 'JPEG', 'PDF'],
                'output_formats': ['structured_data', 'insights', 'comparisons']
            }
        }

    def clear_history(self) -> None:
        """Clear query history."""
        self.query_history.clear()