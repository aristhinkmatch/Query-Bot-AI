"""
Chart Analyzer - Task 11
Palm Plantation Intelligence System

This module provides chart analysis capabilities for production charts,
yield graphs, and budget visualizations using Nemotron.
"""

import asyncio
import time
from datetime import datetime
from typing import Dict, List, Optional, Any, Tuple
from dataclasses import dataclass, asdict

from llm.nemotron_client import NemotronClient, ChartAnalysis


@dataclass
class ChartMetrics:
    """Chart metrics extraction."""
    metric_name: str
    unit: str
    time_period: str
    frequency: str  # daily, weekly, monthly
    data_points: List[Dict[str, Any]]

    def to_dict(self) -> Dict:
        return asdict(self)


@dataclass
class TrendAnalysis:
    """Trend analysis result."""
    direction: str  # increasing, decreasing, stable, volatile
    strength: float  # 0-1 scale
    change_pct: float
    consistency: float  # 0-1 scale
    forecast_trend: str

    def to_dict(self) -> Dict:
        return asdict(self)


@dataclass
class AnomalyDetection:
    """Anomaly detection result."""
    detected: bool
    anomalies: List[Dict[str, Any]]
    severity_distribution: Dict[str, int]
    possible_causes: List[str]

    def to_dict(self) -> Dict:
        return asdict(self)


class ChartAnalyzer:
    """
    Service for analyzing production charts and visualizations.

    Features:
    - Chart type detection
    - Metric extraction
    - Trend analysis
    - Anomaly detection
    - Data point extraction
    - Insight generation
    """

    def __init__(self):
        """Initialize chart analyzer."""
        self.nemotron = NemotronClient()
        self.analysis_history = []
        self.performance_stats = {
            'charts_analyzed': 0,
            'total_processing_time': 0.0,
            'avg_processing_time': 0.0
        }

    async def analyze_production_chart(
        self,
        chart_image: bytes,
        chart_type: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Analyze production chart and extract insights.

        Args:
            chart_image: Chart image bytes
            chart_type: Optional chart type hint

        Returns:
            Dictionary with comprehensive analysis
        """
        start_time = time.time()

        try:
            # Extract chart data with Nemotron
            chart_result = await self.nemotron.extract_chart_data(chart_image)

            # Parse chart metrics
            metrics = await self._extract_chart_metrics(chart_result)

            # Analyze trends
            trend_analysis = await self._analyze_trends(metrics)

            # Detect anomalies
            anomaly_detection = await self._detect_anomalies(metrics)

            # Generate insights
            insights = await self._generate_insights(
                chart_result, metrics, trend_analysis, anomaly_detection
            )

            # Calculate confidence score
            confidence_score = self._calculate_confidence(
                chart_result, metrics, anomaly_detection
            )

            processing_time = time.time() - start_time

            # Update stats
            self._update_stats(processing_time)

            result = {
                'status': 'success',
                'chart_analysis': {
                    'chart_type': chart_type or 'production_chart',
                    'metrics': metrics.to_dict(),
                    'trend_analysis': trend_analysis.to_dict(),
                    'anomaly_detection': anomaly_detection.to_dict(),
                    'insights': insights,
                    'chart_data': chart_result.to_dict(),
                    'confidence_score': confidence_score
                },
                'performance': {
                    'processing_time': round(processing_time, 3),
                    'timestamp': datetime.now().isoformat()
                }
            }

            # Store in history
            self.analysis_history.append({
                'timestamp': datetime.now(),
                'chart_type': chart_type or 'production_chart',
                'confidence': confidence_score,
                'processing_time': processing_time
            })

            return result

        except Exception as e:
            return {
                'status': 'error',
                'error': str(e),
                'processing_time': time.time() - start_time
            }

    async def _extract_chart_metrics(self, chart_result: ChartAnalysis) -> ChartMetrics:
        """Extract metrics from chart analysis."""
        metric_name = chart_result.metric
        time_period = chart_result.period

        # Determine unit based on metric
        unit = self._determine_unit(metric_name)

        # Determine frequency based on period
        frequency = self._determine_frequency(time_period)

        # Extract data points
        data_points = chart_result.extracted_values

        return ChartMetrics(
            metric_name=metric_name,
            unit=unit,
            time_period=time_period,
            frequency=frequency,
            data_points=data_points
        )

    def _determine_unit(self, metric_name: str) -> str:
        """Determine unit based on metric name."""
        metric_lower = metric_name.lower()

        if 'tbs' in metric_lower:
            return 'tons'
        elif 'cpo' in metric_lower:
            return '%'
        elif 'pk' in metric_lower:
            return '%'
        elif 'budget' in metric_lower or 'cost' in metric_lower:
            return 'USD'
        elif 'yield' in metric_lower:
            return '%'
        else:
            return 'units'

    def _determine_frequency(self, time_period: str) -> str:
        """Determine data frequency from time period."""
        period_lower = time_period.lower()

        if 'day' in period_lower or 'daily' in period_lower:
            return 'daily'
        elif 'week' in period_lower or 'weekly' in period_lower:
            return 'weekly'
        elif 'month' in period_lower or 'monthly' in period_lower:
            return 'monthly'
        elif 'quarter' in period_lower or 'q1' in period_lower:
            return 'quarterly'
        elif 'year' in period_lower or 'annual' in period_lower:
            return 'yearly'
        else:
            return 'unknown'

    async def _analyze_trends(self, metrics: ChartMetrics) -> TrendAnalysis:
        """Analyze trends in the data."""
        if not metrics.data_points:
            return TrendAnalysis(
                direction='stable',
                strength=0.0,
                change_pct=0.0,
                consistency=0.0,
                forecast_trend='stable'
            )

        # Extract values
        values = [dp.get('value', 0) for dp in metrics.data_points if 'value' in dp]

        if len(values) < 2:
            return TrendAnalysis(
                direction='stable',
                strength=0.0,
                change_pct=0.0,
                consistency=1.0,
                forecast_trend='stable'
            )

        # Calculate trend direction
        first_value = values[0]
        last_value = values[-1]
        change_pct = ((last_value - first_value) / first_value * 100) if first_value > 0 else 0

        # Determine direction
        if change_pct > 5:
            direction = 'increasing'
        elif change_pct < -5:
            direction = 'decreasing'
        else:
            direction = 'stable'

        # Calculate trend strength (based on magnitude of change)
        strength = min(abs(change_pct) / 20, 1.0)  # Cap at 20% = full strength

        # Calculate consistency (inverse of variance)
        if len(values) > 1:
            import statistics
            mean_val = statistics.mean(values)
            variance = statistics.variance(values) if len(values) > 1 else 0
            cv = (variance ** 0.5) / mean_val if mean_val > 0 else 0
            consistency = max(0.0, 1.0 - cv)  # Lower variance = higher consistency
        else:
            consistency = 1.0

        # Forecast trend (simplified)
        forecast_trend = direction

        return TrendAnalysis(
            direction=direction,
            strength=strength,
            change_pct=change_pct,
            consistency=consistency,
            forecast_trend=forecast_trend
        )

    async def _detect_anomalies(self, metrics: ChartMetrics) -> AnomalyDetection:
        """Detect anomalies in the data."""
        if not metrics.data_points:
            return AnomalyDetection(
                detected=False,
                anomalies=[],
                severity_distribution={'low': 0, 'medium': 0, 'high': 0},
                possible_causes=['insufficient_data']
            )

        # Extract values and identify outliers
        values = [dp.get('value', 0) for dp in metrics.data_points if 'value' in dp]

        if len(values) < 3:
            return AnomalyDetection(
                detected=False,
                anomalies=[],
                severity_distribution={'low': 0, 'medium': 0, 'high': 0},
                possible_causes=['insufficient_data_points']
            )

        # Calculate statistics
        import statistics
        mean_val = statistics.mean(values)
        std_dev = statistics.stdev(values) if len(values) > 1 else 0

        # Detect anomalies (>2 standard deviations from mean)
        anomalies = []
        for i, dp in enumerate(metrics.data_points):
            value = dp.get('value', 0)
            z_score = abs((value - mean_val) / std_dev) if std_dev > 0 else 0

            if z_score > 2.0:
                # Determine severity
                if z_score > 3.0:
                    severity = 'high'
                elif z_score > 2.5:
                    severity = 'medium'
                else:
                    severity = 'low'

                anomalies.append({
                    'index': i,
                    'value': value,
                    'z_score': round(z_score, 2),
                    'severity': severity,
                    'deviation_pct': round(((value - mean_val) / mean_val * 100), 2) if mean_val > 0 else 0,
                    'date': dp.get('date', f'Point {i+1}')
                })

        # Count by severity
        severity_counts = {'low': 0, 'medium': 0, 'high': 0}
        for anomaly in anomalies:
            severity_counts[anomaly['severity']] += 1

        # Suggest possible causes
        possible_causes = self._suggest_anomaly_causes(anomalies, metrics)

        return AnomalyDetection(
            detected=len(anomalies) > 0,
            anomalies=anomalies,
            severity_distribution=severity_counts,
            possible_causes=possible_causes
        )

    def _suggest_anomaly_causes(self, anomalies: List[Dict], metrics: ChartMetrics) -> List[str]:
        """Suggest possible causes for anomalies."""
        causes = []

        metric_lower = metrics.metric_name.lower()

        if 'tbs' in metric_lower:
            causes = [
                'Weather conditions (rain, drought)',
                'Maintenance shutdown',
                'Third-party supply variability',
                'Harvest schedule changes',
                'Labor availability'
            ]
        elif 'cpo' in metric_lower:
            causes = [
                'Fruit quality variation',
                'Processing equipment efficiency',
                'Mill maintenance',
                'Third-party TBS quality',
                'Weather impact on extraction'
            ]
        elif 'budget' in metric_lower:
            causes = [
                'Unplanned expenses',
                'Cost fluctuations',
                'Maintenance overruns',
                'Third-party service changes',
                'Price volatility'
            ]
        else:
            causes = [
                'Operational changes',
                'External factors',
                'Measurement error',
                'Data collection issues'
            ]

        return causes[:5]  # Top 5 causes

    async def _generate_insights(
        self,
        chart_result: ChartAnalysis,
        metrics: ChartMetrics,
        trend: TrendAnalysis,
        anomalies: AnomalyDetection
    ) -> List[str]:
        """Generate insights from analysis."""
        insights = []

        # Trend insights
        if trend.direction == 'increasing':
            insights.append(
                f"{metrics.metric_name} shows positive trend ({trend.change_pct:+.1f}% over period)"
            )
        elif trend.direction == 'decreasing':
            insights.append(
                f"{metrics.metric_name} declining by {abs(trend.change_pct):.1f}% - investigate causes"
            )
        else:
            insights.append(
                f"{metrics.metric_name} remains stable (variation: ±{abs(trend.change_pct):.1f}%)"
            )

        # Strength and consistency insights
        if trend.strength > 0.7:
            insights.append("Strong trend detected - likely sustained change")
        elif trend.strength < 0.3:
            insights.append("Weak trend - may be temporary fluctuation")

        if trend.consistency > 0.8:
            insights.append("Consistent performance with low variability")
        elif trend.consistency < 0.5:
            insights.append("High variability - inconsistent performance")

        # Anomaly insights
        if anomalies.detected:
            total_anomalies = len(anomalies.anomalies)
            high_severity = anomalies.severity_distribution['high']

            if high_severity > 0:
                insights.append(
                    f"{high_severity} high-severity anomaly detected - requires immediate attention"
                )

            insights.append(
                f"Total of {total_anomalies} anomalies detected across {len(metrics.data_points)} data points"
            )
        else:
            insights.append("No significant anomalies detected - data quality appears good")

        # Forecast insight
        if trend.direction != 'stable':
            insights.append(
                f"Forecast: {trend.forecast_trend} trend expected to continue"
            )

        # Overall assessment
        if trend.direction == 'increasing' and not anomalies.detected:
            insights.append("Overall: Positive performance with stable operations")
        elif trend.direction == 'decreasing' or anomalies.detected:
            insights.append("Overall: Requires investigation and corrective action")

        return insights[:8]  # Top 8 insights

    def _calculate_confidence(
        self,
        chart_result: ChartAnalysis,
        metrics: ChartMetrics,
        anomalies: AnomalyDetection
    ) -> float:
        """Calculate overall confidence score."""
        confidence = chart_result.confidence

        # Adjust based on data quality
        if len(metrics.data_points) < 5:
            confidence *= 0.8
        elif len(metrics.data_points) > 20:
            confidence *= 1.1

        # Adjust based on anomalies
        if anomalies.detected:
            anomaly_rate = len(anomalies.anomalies) / len(metrics.data_points)
            if anomaly_rate > 0.2:  # >20% anomalies
                confidence *= 0.7

        # Cap at 1.0
        return min(1.0, confidence)

    def _update_stats(self, processing_time: float) -> None:
        """Update performance statistics."""
        self.performance_stats['charts_analyzed'] += 1
        self.performance_stats['total_processing_time'] += processing_time

        total = self.performance_stats['charts_analyzed']
        self.performance_stats['avg_processing_time'] = (
            self.performance_stats['total_processing_time'] / total
        )

    def get_analysis_statistics(self) -> Dict[str, Any]:
        """Get chart analysis statistics."""
        history = self.analysis_history[-50:]  # Last 50 analyses

        if not history:
            return {
                'status': 'no_data',
                'message': 'No charts analyzed yet'
            }

        # Calculate statistics
        confidences = [h['confidence'] for h in history]
        processing_times = [h['processing_time'] for h in history]

        return {
            'status': 'success',
            'total_analyses': len(self.analysis_history),
            'recent_analyses': {
                'count': len(history),
                'avg_confidence': round(sum(confidences) / len(confidences), 3),
                'avg_processing_time': round(sum(processing_times) / len(processing_times), 3)
            },
            'performance': {
                'charts_analyzed': self.performance_stats['charts_analyzed'],
                'avg_processing_time': round(self.performance_stats['avg_processing_time'], 3),
                'total_time': round(self.performance_stats['total_processing_time'], 2)
            },
            'chart_types': list(set(h['chart_type'] for h in history))
        }

    async def batch_analyze_charts(
        self,
        charts: List[Tuple[bytes, Optional[str]]]
    ) -> List[Dict[str, Any]]:
        """
        Analyze multiple charts in batch.

        Args:
            charts: List of (chart_image, chart_type) tuples

        Returns:
            List of analysis results
        """
        tasks = []
        for chart_data, chart_type in charts:
            task = self.analyze_production_chart(chart_data, chart_type)
            tasks.append(task)

        results = await asyncio.gather(*tasks, return_exceptions=True)

        # Convert exceptions to error results
        final_results = []
        for i, result in enumerate(results):
            if isinstance(result, Exception):
                final_results.append({
                    'status': 'error',
                    'error': str(result),
                    'chart_index': i
                })
            else:
                final_results.append(result)

        return final_results

    def get_supported_chart_types(self) -> List[str]:
        """Get list of supported chart types."""
        return [
            'production_chart',
            'tbs_chart',
            'cpo_yield_chart',
            'pk_yield_chart',
            'budget_chart',
            'efficiency_chart',
            'cost_analysis_chart',
            'yield_comparison_chart',
            'trend_analysis_chart',
            'variance_chart'
        ]