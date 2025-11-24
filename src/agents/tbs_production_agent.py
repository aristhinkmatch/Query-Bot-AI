"""
TBS Production Agent - Task 2
Palm Plantation Intelligence System

This agent specializes in daily TBS (Tandan Buah Segar/Fresh Fruit Bunches) 
monitoring from own and third-party sources, providing production insights,
performance analytics, and alerting capabilities.
"""

from datetime import datetime, timedelta, timezone
from typing import Dict, List, Optional, Tuple
import logging
from sqlalchemy.orm import Session
from sqlalchemy import func, and_, desc
import pandas as pd
import numpy as np
import json

try:
    # Relative import for package usage
    from ..database import SessionLocal
    from ..models import PlantationProduction, PlantationEstate, BSPDomainMetrics
except ImportError:
    # Absolute import for standalone execution
    from database import SessionLocal
    from models import PlantationProduction, PlantationEstate, BSPDomainMetrics

# Configure logging
logger = logging.getLogger(__name__)

class TBSProductionAgent:
    """
    Specialized agent for TBS production monitoring and analysis.
    
    Capabilities:
    - Daily TBS monitoring from multiple sources
    - Performance analytics and trend analysis
    - Alert system for production issues
    - Source optimization recommendations
    - Production forecasting and planning
    """
    
    def __init__(self, session: Session = None):
        self.session = session or SessionLocal()
        self.performance_thresholds = {
            'efficiency_warning': 0.75,  # TBS efficiency below 75%
            'efficiency_critical': 0.65,  # TBS efficiency below 65%
            'volume_variance': 0.20,     # 20% variance from expected
            'source_imbalance': 0.30     # 30% imbalance between sources
        }
        
    def get_daily_tbs_summary(self, date: datetime = None, estate_id: int = None) -> Dict:
        """
        Get daily TBS summary for monitoring dashboard.
        
        Args:
            date: Specific date to analyze (default: today)
            estate_id: Specific estate ID (default: all estates)
            
        Returns:
            Dict containing TBS summary and performance metrics
        """
        try:
            # Default to yesterday for daily summary
            if date is None:
                date = datetime.now(timezone.utc).date() - timedelta(days=1)
            
            date = datetime.combine(date, datetime.min.time()).replace(tzinfo=timezone.utc)
            date_end = date + timedelta(days=1)
            
            # Build query
            query = self.session.query(PlantationProduction).filter(
                and_(
                    PlantationProduction.production_date >= date,
                    PlantationProduction.production_date < date_end
                )
            )
            
            if estate_id:
                query = query.filter(PlantationProduction.estate_id == estate_id)
            
            records = query.all()
            
            if not records:
                return {
                    'date': date.date().isoformat(),
                    'status': 'no_data',
                    'message': 'No production data found for specified date'
                }
            
            # Aggregate data
            total_tbs_receive = sum(r.tbs_receive for r in records)
            total_tbs_home = sum(r.tbs_home_ground for r in records)
            total_tbs_third_party = sum(r.tbs_third_party for r in records)
            total_ffb_processed = sum(r.ffb_process for r in records)
            
            # Calculate source percentages
            total_tbs_sources = total_tbs_home + total_tbs_third_party
            home_percentage = (total_tbs_home / total_tbs_sources * 100) if total_tbs_sources > 0 else 0
            third_party_percentage = (total_tbs_third_party / total_tbs_sources * 100) if total_tbs_sources > 0 else 0
            
            # Calculate efficiency metrics
            efficiency = (total_ffb_processed / total_tbs_receive) if total_tbs_receive > 0 else 0
            
            # Estate breakdown
            estate_breakdown = []
            for record in records:
                estate = self.session.query(PlantationEstate).filter(
                    PlantationEstate.id == record.estate_id
                ).first()
                
                estate_breakdown.append({
                    'estate_code': estate.estate_code if estate else 'Unknown',
                    'estate_name': estate.estate_name if estate else 'Unknown Estate',
                    'tbs_receive': record.tbs_receive,
                    'tbs_home_ground': record.tbs_home_ground,
                    'tbs_third_party': record.tbs_third_party,
                    'ffb_processed': record.ffb_process,
                    'efficiency': record.tbs_efficiency or 0,
                    'status': self._assess_record_status(record)
                })
            
            return {
                'date': date.date().isoformat(),
                'status': 'success',
                'summary': {
                    'total_tbs_receive': total_tbs_receive,
                    'total_tbs_home_ground': total_tbs_home,
                    'total_tbs_third_party': total_tbs_third_party,
                    'total_ffb_processed': total_ffb_processed,
                    'overall_efficiency': round(efficiency, 4),
                    'source_breakdown': {
                        'home_ground_percentage': round(home_percentage, 2),
                        'third_party_percentage': round(third_party_percentage, 2),
                        'balance_status': 'balanced' if abs(home_percentage - third_party_percentage) < 30 else 'imbalanced'
                    }
                },
                'estate_breakdown': estate_breakdown,
                'performance_alerts': self._generate_performance_alerts(records),
                'recommendations': self._generate_tbs_recommendations(records)
            }
            
        except Exception as e:
            logger.error(f"Error generating daily TBS summary: {e}")
            return {
                'date': date.date().isoformat() if date else None,
                'status': 'error',
                'message': str(e)
            }
    
    def get_tbs_trend_analysis(self, start_date: datetime, end_date: datetime, 
                             estate_id: int = None) -> Dict:
        """
        Analyze TBS trends over a specified period.
        
        Args:
            start_date: Start date for analysis
            end_date: End date for analysis
            estate_id: Specific estate ID (default: all estates)
            
        Returns:
            Dict containing trend analysis and insights
        """
        try:
            # Build query
            query = self.session.query(PlantationProduction).filter(
                and_(
                    PlantationProduction.production_date >= start_date,
                    PlantationProduction.production_date <= end_date
                )
            )
            
            if estate_id:
                query = query.filter(PlantationProduction.estate_id == estate_id)
            
            records = query.order_by(PlantationProduction.production_date).all()
            
            if len(records) < 7:
                return {
                    'status': 'insufficient_data',
                    'message': f'Need at least 7 days of data for trend analysis. Found {len(records)} records.'
                }
            
            # Convert to DataFrame for analysis
            data = []
            for record in records:
                estate = self.session.query(PlantationEstate).filter(
                    PlantationEstate.id == record.estate_id
                ).first()
                
                data.append({
                    'date': record.production_date.date(),
                    'estate_code': estate.estate_code if estate else 'Unknown',
                    'tbs_receive': record.tbs_receive,
                    'tbs_home_ground': record.tbs_home_ground,
                    'tbs_third_party': record.tbs_third_party,
                    'ffb_processed': record.ffb_process,
                    'efficiency': record.tbs_efficiency or 0
                })
            
            df = pd.DataFrame(data)
            
            # Calculate trends
            daily_totals = df.groupby('date').agg({
                'tbs_receive': 'sum',
                'tbs_home_ground': 'sum',
                'tbs_third_party': 'sum',
                'ffb_processed': 'sum',
                'efficiency': 'mean'
            }).reset_index()
            
            # Calculate moving averages
            daily_totals['tbs_ma_7d'] = daily_totals['tbs_receive'].rolling(window=7).mean()
            daily_totals['efficiency_ma_7d'] = daily_totals['efficiency'].rolling(window=7).mean()
            
            # Calculate trends (simple linear regression)
            days = np.arange(len(daily_totals))
            tbs_trend = np.polyfit(days, daily_totals['tbs_receive'], 1)[0]
            efficiency_trend = np.polyfit(days, daily_totals['efficiency'], 1)[0]
            
            # Source trend analysis
            source_trends = {
                'home_ground_trend': np.polyfit(days, daily_totals['tbs_home_ground'], 1)[0],
                'third_party_trend': np.polyfit(days, daily_totals['tbs_third_party'], 1)[0]
            }
            
            # Identify patterns
            patterns = self._identify_tbs_patterns(daily_totals)
            
            # Performance insights
            insights = self._generate_trend_insights(daily_totals, tbs_trend, efficiency_trend, source_trends)
            
            return {
                'period': {
                    'start_date': start_date.date().isoformat(),
                    'end_date': end_date.date().isoformat(),
                    'total_days': len(daily_totals),
                    'records_analyzed': len(records)
                },
                'trend_analysis': {
                    'tbs_volume_trend': {
                        'direction': 'increasing' if tbs_trend > 0 else 'decreasing' if tbs_trend < 0 else 'stable',
                        'slope': round(tbs_trend, 2),
                        'strength': self._calculate_trend_strength(daily_totals['tbs_receive'])
                    },
                    'efficiency_trend': {
                        'direction': 'improving' if efficiency_trend > 0 else 'declining' if efficiency_trend < 0 else 'stable',
                        'slope': round(efficiency_trend, 6),
                        'strength': self._calculate_trend_strength(daily_totals['efficiency'])
                    },
                    'source_balance_trend': {
                        'home_ground_trend': source_trends['home_ground_trend'],
                        'third_party_trend': source_trends['third_party_trend'],
                        'balance_health': self._assess_source_balance_trend(source_trends)
                    }
                },
                'daily_data': daily_totals.to_dict('records'),
                'patterns': patterns,
                'insights': insights,
                'recommendations': self._generate_trend_recommendations(tbs_trend, efficiency_trend, source_trends)
            }
            
        except Exception as e:
            logger.error(f"Error generating TBS trend analysis: {e}")
            return {
                'status': 'error',
                'message': str(e)
            }
    
    def monitor_source_optimization(self, period_days: int = 30) -> Dict:
        """
        Monitor TBS source optimization and suggest improvements.
        
        Args:
            period_days: Period in days to analyze source optimization
            
        Returns:
            Dict containing source optimization analysis and recommendations
        """
        try:
            end_date = datetime.now(timezone.utc)
            start_date = end_date - timedelta(days=period_days)
            
            # Get production data for the period
            records = self.session.query(PlantationProduction).filter(
                and_(
                    PlantationProduction.production_date >= start_date,
                    PlantationProduction.production_date < end_date,
                    PlantationProduction.tbs_receive > 0
                )
            ).all()
            
            if not records:
                return {
                    'status': 'no_data',
                    'message': f'No TBS data found for the last {period_days} days'
                }
            
            # Analyze source distribution
            total_home_ground = sum(r.tbs_home_ground for r in records)
            total_third_party = sum(r.tbs_third_party for r in records)
            total_tbs = total_home_ground + total_third_party
            
            if total_tbs == 0:
                return {
                    'status': 'no_tbs_data',
                    'message': 'No TBS received in the analyzed period'
                }
            
            # Calculate source percentages
            home_ground_percentage = (total_home_ground / total_tbs) * 100
            third_party_percentage = (total_third_party / total_tbs) * 100
            
            # Analyze source efficiency
            home_ground_efficiency = []
            third_party_efficiency = []
            
            for record in records:
                if record.tbs_home_ground > 0:
                    home_ground_efficiency.append(record.tbs_efficiency or 0)
                if record.tbs_third_party > 0:
                    third_party_efficiency.append(record.tbs_efficiency or 0)
            
            avg_home_efficiency = np.mean(home_ground_efficiency) if home_ground_efficiency else 0
            avg_third_party_efficiency = np.mean(third_party_efficiency) if third_party_efficiency else 0
            
            # Cost analysis (simplified - actual costs would depend on contracts)
            # Assume third-party costs are typically 10-15% higher
            estimated_home_cost = total_home_ground  # Base cost = 1.0
            estimated_third_party_cost = total_third_party * 1.12  # 12% premium
            
            total_estimated_cost = estimated_home_cost + estimated_third_party_cost
            
            # Optimization scenarios
            scenarios = self._calculate_optimization_scenarios(
                home_ground_percentage, 
                third_party_percentage,
                avg_home_efficiency,
                avg_third_party_efficiency
            )
            
            # Performance by day of week
            daily_source_pattern = self._analyze_daily_source_patterns(records)
            
            return {
                'analysis_period': {
                    'start_date': start_date.date().isoformat(),
                    'end_date': end_date.date().isoformat(),
                    'total_days': period_days,
                    'records_analyzed': len(records)
                },
                'current_source_distribution': {
                    'home_ground': {
                        'volume': total_home_ground,
                        'percentage': round(home_ground_percentage, 2),
                        'average_efficiency': round(avg_home_efficiency, 4),
                        'estimated_cost': round(estimated_home_cost, 2)
                    },
                    'third_party': {
                        'volume': total_third_party,
                        'percentage': round(third_party_percentage, 2),
                        'average_efficiency': round(avg_third_party_efficiency, 4),
                        'estimated_cost': round(estimated_third_party_cost, 2)
                    },
                    'total_volume': total_tbs,
                    'total_estimated_cost': round(total_estimated_cost, 2)
                },
                'source_balance_assessment': {
                    'balance_ratio': round(home_ground_percentage / third_party_percentage if third_party_percentage > 0 else float('inf'), 2),
                    'balance_status': 'optimal' if 40 <= home_ground_percentage <= 70 else 'needs_adjustment',
                    'risk_assessment': self._assess_source_risk(home_ground_percentage, avg_home_efficiency, avg_third_party_efficiency)
                },
                'optimization_scenarios': scenarios,
                'daily_patterns': daily_source_pattern,
                'key_insights': self._generate_source_insights(home_ground_percentage, avg_home_efficiency, avg_third_party_efficiency),
                'recommendations': self._generate_source_recommendations(scenarios, daily_source_pattern)
            }
            
        except Exception as e:
            logger.error(f"Error analyzing source optimization: {e}")
            return {
                'status': 'error',
                'message': str(e)
            }
    
    def generate_performance_alerts(self, date: datetime = None) -> List[Dict]:
        """
        Generate performance alerts for TBS production.
        
        Args:
            date: Date to check for alerts (default: yesterday)
            
        Returns:
            List of alert dictionaries
        """
        try:
            if date is None:
                date = datetime.now(timezone.utc).date() - timedelta(days=1)
            
            date = datetime.combine(date, datetime.min.time()).replace(tzinfo=timezone.utc)
            date_end = date + timedelta(days=1)
            
            alerts = []
            
            # Check daily performance
            records = self.session.query(PlantationProduction).filter(
                and_(
                    PlantationProduction.production_date >= date,
                    PlantationProduction.production_date < date_end,
                    PlantationProduction.tbs_receive > 0
                )
            ).all()
            
            for record in records:
                estate = self.session.query(PlantationEstate).filter(
                    PlantationEstate.id == record.estate_id
                ).first()
                
                estate_name = estate.estate_name if estate else f"Estate {record.estate_id}"
                
                # Check efficiency thresholds
                if record.tbs_efficiency and record.tbs_efficiency < self.performance_thresholds['efficiency_critical']:
                    alerts.append({
                        'type': 'critical',
                        'category': 'efficiency',
                        'estate': estate_name,
                        'date': date.date().isoformat(),
                        'message': f'Critical TBS efficiency detected: {record.tbs_efficiency:.2%}',
                        'value': record.tbs_efficiency,
                        'threshold': self.performance_thresholds['efficiency_critical'],
                        'action_required': True
                    })
                elif record.tbs_efficiency and record.tbs_efficiency < self.performance_thresholds['efficiency_warning']:
                    alerts.append({
                        'type': 'warning',
                        'category': 'efficiency',
                        'estate': estate_name,
                        'date': date.date().isoformat(),
                        'message': f'Low TBS efficiency detected: {record.tbs_efficiency:.2%}',
                        'value': record.tbs_efficiency,
                        'threshold': self.performance_thresholds['efficiency_warning'],
                        'action_required': True
                    })
                
                # Check source imbalance
                if record.tbs_third_party > 0 and record.tbs_home_ground > 0:
                    total_sources = record.tbs_third_party + record.tbs_home_ground
                    third_party_ratio = record.tbs_third_party / total_sources
                    
                    if third_party_ratio > 0.8:
                        alerts.append({
                            'type': 'warning',
                            'category': 'source_balance',
                            'estate': estate_name,
                            'date': date.date().isoformat(),
                            'message': f'High dependency on third-party TBS: {third_party_ratio:.1%}',
                            'value': third_party_ratio,
                            'threshold': 0.8,
                            'action_required': True
                        })
                
                # Check volume variance
                avg_daily_tbs = self._get_average_daily_tbs(record.estate_id, 30)
                if avg_daily_tbs and record.tbs_receive > 0:
                    variance = abs(record.tbs_receive - avg_daily_tbs) / avg_daily_tbs
                    if variance > self.performance_thresholds['volume_variance']:
                        alerts.append({
                            'type': 'info',
                            'category': 'volume_variance',
                            'estate': estate_name,
                            'date': date.date().isoformat(),
                            'message': f'Significant TBS volume variance: {variance:.1%} from 30-day average',
                            'value': variance,
                            'threshold': self.performance_thresholds['volume_variance'],
                            'action_required': False
                        })
            
            return alerts
            
        except Exception as e:
            logger.error(f"Error generating performance alerts: {e}")
            return [{
                'type': 'error',
                'category': 'system',
                'message': f'Failed to generate alerts: {str(e)}',
                'action_required': False
            }]
    
    def _assess_record_status(self, record: PlantationProduction) -> str:
        """Assess the status of a production record."""
        if not record.tbs_receive or record.tbs_receive == 0:
            return 'no_production'
        elif not record.tbs_efficiency:
            return 'efficiency_missing'
        elif record.tbs_efficiency < self.performance_thresholds['efficiency_critical']:
            return 'critical'
        elif record.tbs_efficiency < self.performance_thresholds['efficiency_warning']:
            return 'warning'
        else:
            return 'normal'
    
    def _generate_performance_alerts(self, records: List[PlantationProduction]) -> List[Dict]:
        """Generate performance alerts from production records."""
        alerts = []
        for record in records:
            status = self._assess_record_status(record)
            if status in ['critical', 'warning']:
                alerts.append({
                    'estate_id': record.estate_id,
                    'status': status,
                    'message': f"{status.capitalize()} TBS efficiency: {record.tbs_efficiency:.2%}",
                    'efficiency': record.tbs_efficiency
                })
        return alerts
    
    def _generate_tbs_recommendations(self, records: List[PlantationProduction]) -> List[Dict]:
        """Generate TBS-specific recommendations."""
        recommendations = []
        
        if not records:
            return recommendations
        
        # Analyze overall performance
        avg_efficiency = np.mean([r.tbs_efficiency or 0 for r in records if r.tbs_efficiency])
        
        if avg_efficiency < 0.7:
            recommendations.append({
                'priority': 'high',
                'category': 'efficiency',
                'title': 'TBS Efficiency Improvement Needed',
                'description': 'Overall TBS efficiency is below target. Consider reviewing harvesting practices and transportation efficiency.'
            })
        
        # Check source distribution
        total_home = sum(r.tbs_home_ground for r in records)
        total_third = sum(r.tbs_third_party for r in records)
        total_sources = total_home + total_third
        
        if total_sources > 0:
            third_party_ratio = total_third / total_sources
            if third_party_ratio > 0.6:
                recommendations.append({
                    'priority': 'medium',
                    'category': 'source_optimization',
                    'title': 'Reduce Third-Party Dependency',
                    'description': f'High third-party TBS usage ({third_party_ratio:.1%}). Consider increasing own plantation harvesting capacity.'
                })
        
        return recommendations
    
    def _identify_tbs_patterns(self, df: pd.DataFrame) -> List[str]:
        """Identify patterns in TBS data."""
        patterns = []
        
        # Check for weekly patterns
        if len(df) >= 14:  # At least 2 weeks
            df['day_of_week'] = pd.to_datetime(df['date']).dt.dayofweek
            weekly_pattern = df.groupby('day_of_week')['tbs_receive'].mean()
            max_day = weekly_pattern.idxmax()
            min_day = weekly_pattern.idxmin()
            
            if abs(weekly_pattern[max_day] - weekly_pattern[min_day]) / weekly_pattern.mean() > 0.2:
                day_names = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday']
                patterns.append(f"TBS volume peaks on {day_names[max_day]}s and drops on {day_names[min_day]}s")
        
        return patterns
    
    def _generate_trend_insights(self, df: pd.DataFrame, tbs_trend: float, 
                                efficiency_trend: float, source_trends: Dict) -> List[str]:
        """Generate insights from trend analysis."""
        insights = []
        
        # TBS volume trend
        if abs(tbs_trend) > df['tbs_receive'].std() * 0.1:
            direction = "increasing" if tbs_trend > 0 else "decreasing"
            insights.append(f"TBS volume is {direction} over the analyzed period")
        
        # Efficiency trend
        if abs(efficiency_trend) > 0.001:
            direction = "improving" if efficiency_trend > 0 else "declining"
            insights.append(f"TBS processing efficiency is {direction} trend")
        
        # Source trends
        home_trend = source_trends['home_ground_trend']
        third_party_trend = source_trends['third_party_trend']
        
        if home_trend > third_party_trend * 1.5:
            insights.append("Own plantation TBS sourcing is growing faster than third-party")
        elif third_party_trend > home_trend * 1.5:
            insights.append("Third-party TBS dependency is increasing significantly")
        
        return insights
    
    def _generate_trend_recommendations(self, tbs_trend: float, efficiency_trend: float, 
                                      source_trends: Dict) -> List[Dict]:
        """Generate recommendations from trend analysis."""
        recommendations = []
        
        if tbs_trend < -100:  # Significant decreasing trend
            recommendations.append({
                'priority': 'high',
                'category': 'volume_decline',
                'title': 'TBS Volume Decline Alert',
                'description': 'TBS volume shows significant declining trend. Investigate harvesting capacity and external factors.'
            })
        
        if efficiency_trend < -0.001:  # Efficiency declining
            recommendations.append({
                'priority': 'high',
                'category': 'efficiency_decline',
                'title': 'Processing Efficiency Decline',
                'description': 'TBS processing efficiency is declining. Review equipment maintenance and processing procedures.'
            })
        
        return recommendations
    
    def _calculate_trend_strength(self, series: pd.Series) -> str:
        """Calculate the strength of a trend."""
        if len(series) < 3:
            return 'insufficient_data'
        
        # Calculate R-squared for linear trend
        x = np.arange(len(series))
        y = series.values
        correlation_matrix = np.corrcoef(x, y)
        correlation = correlation_matrix[0,1]
        r_squared = correlation ** 2
        
        if r_squared > 0.7:
            return 'strong'
        elif r_squared > 0.4:
            return 'moderate'
        else:
            return 'weak'
    
    def _assess_source_balance_trend(self, source_trends: Dict) -> str:
        """Assess source balance trend health."""
        home_trend = source_trends['home_ground_trend']
        third_party_trend = source_trends['third_party_trend']
        
        if abs(home_trend - third_party_trend) < 50:
            return 'stable'
        elif home_trend > third_party_trend:
            return 'shifting_to_home'
        else:
            return 'shifting_to_third_party'
    
    def _calculate_optimization_scenarios(self, home_percentage: float, third_party_percentage: float,
                                        home_efficiency: float, third_party_efficiency: float) -> List[Dict]:
        """Calculate source optimization scenarios."""
        scenarios = []
        
        # Current scenario
        scenarios.append({
            'name': 'Current Mix',
            'description': f'Current source distribution',
            'home_ground_percentage': round(home_percentage, 1),
            'third_party_percentage': round(third_party_percentage, 1),
            'estimated_cost_index': 1.0,
            'efficiency_index': (home_efficiency * home_percentage + third_party_efficiency * third_party_percentage) / 100,
            'risk_level': 'current'
        })
        
        # Optimize for cost
        if home_efficiency > third_party_efficiency:
            scenarios.append({
                'name': 'Cost Optimized',
                'description': 'Increase home ground TBS usage for better cost efficiency',
                'home_ground_percentage': round(home_percentage + 15, 1),
                'third_party_percentage': round(third_party_percentage - 15, 1),
                'estimated_cost_index': 0.95,
                'efficiency_index': home_efficiency,
                'risk_level': 'medium'
            })
        
        # Optimize for balance
        scenarios.append({
            'name': 'Balanced Mix',
            'description': 'Achieve 60/40 home/third-party ratio for risk balance',
            'home_ground_percentage': 60.0,
            'third_party_percentage': 40.0,
            'estimated_cost_index': 0.98,
            'efficiency_index': (home_efficiency * 60 + third_party_efficiency * 40) / 100,
            'risk_level': 'low'
        })
        
        return scenarios
    
    def _analyze_daily_source_patterns(self, records: List[PlantationProduction]) -> Dict:
        """Analyze daily patterns in source usage."""
        if not records:
            return {}
        
        daily_patterns = {}
        for record in records:
            day_name = record.production_date.strftime('%A')
            if day_name not in daily_patterns:
                daily_patterns[day_name] = {'home_ground': 0, 'third_party': 0, 'count': 0}
            
            daily_patterns[day_name]['home_ground'] += record.tbs_home_ground
            daily_patterns[day_name]['third_party'] += record.tbs_third_party
            daily_patterns[day_name]['count'] += 1
        
        # Calculate percentages
        for day in daily_patterns:
            total = daily_patterns[day]['home_ground'] + daily_patterns[day]['third_party']
            if total > 0:
                daily_patterns[day]['home_ground_percentage'] = round(
                    (daily_patterns[day]['home_ground'] / total) * 100, 1
                )
                daily_patterns[day]['third_party_percentage'] = round(
                    (daily_patterns[day]['third_party'] / total) * 100, 1
                )
        
        return daily_patterns
    
    def _assess_source_risk(self, home_percentage: float, home_efficiency: float, 
                          third_party_efficiency: float) -> str:
        """Assess risk level of current source distribution."""
        if home_percentage < 30:
            return 'high'  # Too dependent on third-party
        elif home_percentage > 80:
            return 'medium'  # Low diversification
        elif abs(home_efficiency - third_party_efficiency) > 0.1:
            return 'medium'  # Significant efficiency gap
        else:
            return 'low'
    
    def _generate_source_insights(self, home_percentage: float, home_efficiency: float, 
                                third_party_efficiency: float) -> List[str]:
        """Generate insights about source optimization."""
        insights = []
        
        if home_efficiency > third_party_efficiency * 1.1:
            insights.append(f"Own plantation TBS shows {((home_efficiency/third_party_efficiency-1)*100):.1f}% higher efficiency")
        
        if home_percentage < 40:
            insights.append("Low own plantation TBS usage - consider expanding harvesting capacity")
        elif home_percentage > 70:
            insights.append("High own plantation dependency - consider third-party backup sources")
        
        return insights
    
    def _generate_source_recommendations(self, scenarios: List[Dict], 
                                       daily_patterns: Dict) -> List[Dict]:
        """Generate source optimization recommendations."""
        recommendations = []
        
        # Find best scenario
        best_scenario = min(scenarios, key=lambda x: x['estimated_cost_index'] * (2 - x['efficiency_index']))
        
        if best_scenario['name'] != 'Current Mix':
            recommendations.append({
                'priority': 'medium',
                'category': 'source_optimization',
                'title': f'Optimize to {best_scenario["name"]}',
                'description': best_scenario['description'],
                'estimated_impact': f"Cost reduction: {(1-best_scenario['estimated_cost_index'])*100:.1f}%"
            })
        
        # Daily pattern recommendations
        if daily_patterns:
            # Find day with highest third-party usage
            max_third_party_day = max(daily_patterns.keys(), 
                                    key=lambda x: daily_patterns[x].get('third_party_percentage', 0))
            
            if daily_patterns[max_third_party_day].get('third_party_percentage', 0) > 70:
                recommendations.append({
                    'priority': 'low',
                    'category': 'daily_planning',
                    'title': f'High third-party usage on {max_third_party_day}',
                    'description': f'Consider adjusting scheduling to reduce {max_third_party_day} third-party dependency'
                })
        
        return recommendations
    
    def _get_average_daily_tbs(self, estate_id: int, days: int = 30) -> Optional[float]:
        """Get average daily TBS for an estate over specified days."""
        end_date = datetime.now(timezone.utc)
        start_date = end_date - timedelta(days=days)
        
        result = self.session.query(func.avg(PlantationProduction.tbs_receive)).filter(
            and_(
                PlantationProduction.estate_id == estate_id,
                PlantationProduction.production_date >= start_date,
                PlantationProduction.production_date < end_date,
                PlantationProduction.tbs_receive > 0
            )
        ).scalar()
        
        return float(result) if result else None

def get_tbs_agent(session: Session = None) -> TBSProductionAgent:
    """Factory function to get TBS Production Agent instance."""
    return TBSProductionAgent(session)

if __name__ == "__main__":
    # Test the TBS Production Agent
    agent = TBSProductionAgent()
    
    # Test daily summary
    print("Testing TBS Daily Summary...")
    summary = agent.get_daily_tbs_summary()
    print(f"Daily Summary: {summary}")
    
    # Test performance alerts
    print("\nTesting Performance Alerts...")
    alerts = agent.generate_performance_alerts()
    print(f"Alerts: {alerts}")
    
    agent.session.close()