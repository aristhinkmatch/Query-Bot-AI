"""
HR Metrics Model - Task 7
Palm Plantation Intelligence System

This module defines data models for tracking field worker productivity,
performance metrics, and labor optimization data.
"""

from sqlalchemy import Column, Integer, String, DateTime, Float, Boolean, Text
from sqlalchemy.sql import func
from database import Base


class WorkerProductivity(Base):
    """
    Model for tracking daily worker productivity.

    Stores individual worker performance data including TBS production,
    quality metrics, and efficiency scores.
    """
    __tablename__ = "worker_productivity"

    id = Column(Integer, primary_key=True, index=True)
    production_date = Column(DateTime(timezone=True), nullable=False, index=True)
    worker_id = Column(String(50), nullable=False, index=True)
    worker_name = Column(String(200), nullable=False)
    estate_id = Column(Integer, nullable=False, index=True)

    # Block and Team Information
    block_id = Column(String(50), nullable=False, index=True)
    team_id = Column(String(50), nullable=False, index=True)

    # Production Metrics
    tbs_produced = Column(Float, nullable=False, default=0.0, comment="TBS produced (kg)")
    hours_worked = Column(Float, nullable=False, default=0.0, comment="Hours worked")
    productivity_per_worker = Column(Float, comment="TBS kg per worker")
    productivity_per_hour = Column(Float, comment="TBS kg per hour worked")

    # Quality Metrics
    quality_score = Column(Float, comment="Quality score (0-100)")
    fruit_ripeness_compliance = Column(Float, comment="Ripeness compliance (%)")
    bunch_selection_accuracy = Column(Float, comment="Bunch selection accuracy (%)")
    damage_rate = Column(Float, comment="Percentage of damaged fruit")

    # Safety Metrics
    safety_score = Column(Float, comment="Safety compliance score (0-100)")
    incidents_count = Column(Integer, default=0, comment="Number of safety incidents")
    ppe_compliance = Column(Float, comment="PPE compliance percentage")

    # Attendance and Reliability
    attendance_rate = Column(Float, comment="Attendance rate (0-1)")
    punctuality_score = Column(Float, comment="Punctuality score (0-100)")
    overtime_hours = Column(Float, default=0.0, comment="Overtime hours worked")

    # Performance Scores
    overall_performance_score = Column(Float, comment="Overall performance (0-100)")
    efficiency_score = Column(Float, comment="Efficiency score (0-100)")
    customer_satisfaction = Column(Float, comment="Supervisor satisfaction (0-100)")

    # Cost Metrics
    daily_wage = Column(Float, comment="Daily wage amount")
    labor_cost_per_kg = Column(Float, comment="Labor cost per kg TBS")
    productivity_cost_ratio = Column(Float, comment="Productivity to cost ratio")

    # Environmental Factors
    weather_conditions = Column(String(100), comment="Weather conditions (sunny, rainy, etc.)")
    terrain_difficulty = Column(Float, comment="Terrain difficulty factor (1.0-2.0)")
    block_accessibility = Column(Float, comment="Block accessibility score (0-100)")

    # Training and Development
    training_hours_completed = Column(Float, default=0.0, comment="Training hours this month")
    certifications_earned = Column(String(200), comment="Comma-separated list of certifications")
    skill_level = Column(String(20), default='intermediate', comment="Skill level (beginner, intermediate, advanced)")

    # Comments and Notes
    supervisor_notes = Column(Text, comment="Supervisor comments")
    worker_feedback = Column(Text, comment="Worker self-assessment")
    improvement_areas = Column(Text, comment="Areas needing improvement")

    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())

    def calculate_productivity(self):
        """Calculate productivity metrics."""
        if self.worker_count and self.worker_count > 0:
            self.productivity_per_worker = round(self.tbs_produced / self.worker_count, 2)

        if self.hours_worked and self.hours_worked > 0:
            self.productivity_per_hour = round(self.tbs_produced / self.hours_worked, 2)

    def calculate_efficiency_score(self):
        """Calculate overall efficiency score."""
        # Weighted scoring
        productivity_weight = 0.4
        quality_weight = 0.3
        safety_weight = 0.2
        attendance_weight = 0.1

        productivity_score = min(100, self.productivity_per_worker / 25 * 100)  # Normalize to 100 (2500kg = 100%)
        quality_score = self.quality_score or 70  # Default
        safety_score = self.safety_score or 70  # Default
        attendance_score = (self.attendance_rate or 1.0) * 100

        self.efficiency_score = round(
            (productivity_score * productivity_weight +
             quality_score * quality_weight +
             safety_score * safety_weight +
             attendance_score * attendance_weight), 2
        )

        return self.efficiency_score

    def calculate_cost_metrics(self):
        """Calculate cost-related metrics."""
        if self.daily_wage and self.tbs_produced > 0:
            self.labor_cost_per_kg = round(self.daily_wage / self.tbs_produced, 4)

        if self.productivity_per_worker and self.daily_wage:
            self.productivity_cost_ratio = round(self.productivity_per_worker / self.daily_wage, 4)

    def update_performance_score(self):
        """Update overall performance score."""
        self.calculate_productivity()
        self.calculate_efficiency_score()
        self.calculate_cost_metrics()

        # Overall performance combines efficiency with quality and safety
        self.overall_performance_score = round(
            (self.efficiency_score * 0.6 +
             (self.quality_score or 70) * 0.2 +
             (self.safety_score or 70) * 0.2), 2
        )

    def to_dict(self):
        """Convert model to dictionary."""
        return {
            'id': self.id,
            'production_date': self.production_date.isoformat() if self.production_date else None,
            'worker': {
                'id': self.worker_id,
                'name': self.worker_name,
                'skill_level': self.skill_level
            },
            'estate_id': self.estate_id,
            'assignment': {
                'block_id': self.block_id,
                'team_id': self.team_id
            },
            'production': {
                'tbs_produced': self.tbs_produced,
                'hours_worked': self.hours_worked,
                'productivity_per_worker': self.productivity_per_worker,
                'productivity_per_hour': self.productivity_per_hour
            },
            'quality': {
                'quality_score': self.quality_score,
                'ripeness_compliance': self.fruit_ripeness_compliance,
                'selection_accuracy': self.bunch_selection_accuracy,
                'damage_rate': self.damage_rate
            },
            'safety': {
                'safety_score': self.safety_score,
                'incidents': self.incidents_count,
                'ppe_compliance': self.ppe_compliance
            },
            'reliability': {
                'attendance_rate': self.attendance_rate,
                'punctuality_score': self.punctuality_score,
                'overtime_hours': self.overtime_hours
            },
            'performance': {
                'overall_score': self.overall_performance_score,
                'efficiency_score': self.efficiency_score,
                'customer_satisfaction': self.customer_satisfaction
            },
            'cost': {
                'daily_wage': self.daily_wage,
                'cost_per_kg': self.labor_cost_per_kg,
                'productivity_cost_ratio': self.productivity_cost_ratio
            },
            'environment': {
                'weather': self.weather_conditions,
                'terrain_difficulty': self.terrain_difficulty,
                'accessibility': self.block_accessibility
            },
            'development': {
                'training_hours': self.training_hours_completed,
                'certifications': self.certifications_earned,
                'skill_level': self.skill_level
            },
            'notes': {
                'supervisor': self.supervisor_notes,
                'worker_feedback': self.worker_feedback,
                'improvement_areas': self.improvement_areas
            },
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None
        }

    def __repr__(self):
        return f"<WorkerProductivity(id={self.id}, worker='{self.worker_name}', productivity={self.productivity_per_worker})>"


class TeamPerformance(Base):
    """
    Model for tracking team-level performance metrics.

    Aggregates individual worker performance at team level.
    """
    __tablename__ = "team_performance"

    id = Column(Integer, primary_key=True, index=True)
    report_date = Column(DateTime(timezone=True), nullable=False, index=True)
    team_id = Column(String(50), nullable=False, index=True)
    estate_id = Column(Integer, nullable=False, index=True)

    # Team Composition
    team_size = Column(Integer, nullable=False, default=0)
    workers_count = Column(Integer, default=0, comment="Number of active workers")
    average_skill_level = Column(Float, comment="Average team skill level")

    # Production Metrics
    total_tbs_produced = Column(Float, nullable=False, default=0.0, comment="Total TBS produced (kg)")
    total_hours_worked = Column(Float, nullable=False, default=0.0, comment="Total hours worked")
    average_productivity = Column(Float, comment="Average productivity per worker")
    productivity_target = Column(Float, comment="Team productivity target")
    productivity_achievement = Column(Float, comment="Percentage of target achieved")

    # Quality Metrics
    average_quality_score = Column(Float, comment="Average quality score")
    quality_target = Column(Float, comment="Quality target")
    quality_achievement = Column(Float, comment="Percentage of quality target")

    # Safety Metrics
    average_safety_score = Column(Float, comment="Average safety score")
    total_incidents = Column(Integer, default=0, comment="Total safety incidents")
    incident_rate = Column(Float, comment="Incidents per 100 workers")

    # Performance Rankings
    team_efficiency_score = Column(Float, comment="Overall team efficiency")
    performance_ranking = Column(Integer, comment="Team ranking among all teams")

    # Top and Bottom Performers
    top_performer_name = Column(String(200), comment="Top performer name")
    top_performer_score = Column(Float, comment="Top performer score")
    workers_needing_training = Column(Integer, default=0, comment="Count of workers needing training")

    # Cost Metrics
    total_labor_cost = Column(Float, comment="Total labor cost")
    cost_per_kg = Column(Float, comment="Labor cost per kg")
    cost_efficiency_score = Column(Float, comment="Cost efficiency score")

    # Comparison Metrics
    vs_previous_period = Column(Float, comment="Performance change vs previous period (%)")
    vs_company_average = Column(Float, comment="Performance vs company average (%)")
    vs_industry_benchmark = Column(Float, comment="Performance vs industry benchmark (%)")

    # Recommendations
    improvement_recommendations = Column(Text, comment="Text recommendations")
    training_recommendations = Column(Text, comment="Training recommendations")

    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())

    def calculate_performance_metrics(self):
        """Calculate team performance metrics."""
        if self.workers_count and self.workers_count > 0:
            self.average_productivity = round(self.total_tbs_produced / self.workers_count, 2)

        if self.productivity_target and self.productivity_target > 0:
            self.productivity_achievement = round(
                (self.average_productivity / self.productivity_target) * 100, 2
            )

        if self.quality_target and self.quality_target > 0:
            self.quality_achievement = round(
                (self.average_quality_score / self.quality_target) * 100, 2
            )

        if self.total_tbs_produced and self.total_labor_cost:
            self.cost_per_kg = round(self.total_labor_cost / self.total_tbs_produced, 4)

    def to_dict(self):
        """Convert model to dictionary."""
        return {
            'id': self.id,
            'report_date': self.report_date.isoformat() if self.report_date else None,
            'team_id': self.team_id,
            'estate_id': self.estate_id,
            'composition': {
                'team_size': self.team_size,
                'workers_count': self.workers_count,
                'average_skill_level': self.average_skill_level
            },
            'production': {
                'total_tbs': self.total_tbs_produced,
                'total_hours': self.total_hours_worked,
                'average_productivity': self.average_productivity,
                'target': self.productivity_target,
                'achievement_pct': self.productivity_achievement
            },
            'quality': {
                'average_score': self.average_quality_score,
                'target': self.quality_target,
                'achievement_pct': self.quality_achievement
            },
            'safety': {
                'average_score': self.average_safety_score,
                'total_incidents': self.total_incidents,
                'incident_rate': self.incident_rate
            },
            'performance': {
                'efficiency_score': self.team_efficiency_score,
                'ranking': self.performance_ranking,
                'top_performer': {
                    'name': self.top_performer_name,
                    'score': self.top_performer_score
                }
            },
            'cost': {
                'total_labor_cost': self.total_labor_cost,
                'cost_per_kg': self.cost_per_kg,
                'efficiency_score': self.cost_efficiency_score
            },
            'comparisons': {
                'vs_previous_period': self.vs_previous_period,
                'vs_company_avg': self.vs_company_average,
                'vs_benchmark': self.vs_industry_benchmark
            },
            'recommendations': {
                'improvement': self.improvement_recommendations,
                'training': self.training_recommendations
            },
            'created_at': self.created_at.isoformat() if self.created_at else None
        }

    def __repr__(self):
        return f"<TeamPerformance(id={self.id}, team_id='{self.team_id}', avg_productivity={self.average_productivity})>"


class TrainingRecord(Base):
    """
    Model for tracking training programs and their impact.

    Stores training data and measures impact on productivity.
    """
    __tablename__ = "training_records"

    id = Column(Integer, primary_key=True, index=True)
    worker_id = Column(String(50), nullable=False, index=True)
    worker_name = Column(String(200), nullable=False)
    training_date = Column(DateTime(timezone=True), nullable=False, index=True)
    training_type = Column(String(100), nullable=False, comment="Type of training")
    training_duration = Column(Float, nullable=False, default=0.0, comment="Duration in hours")

    # Training Details
    trainer_name = Column(String(200), comment="Trainer name")
    training_location = Column(String(200), comment="Training location")
    training_modules = Column(Text, comment="JSON string of training modules")
    certification_earned = Column(Boolean, default=False, comment="Whether certification was earned")

    # Performance Tracking
    productivity_before = Column(Float, comment="Productivity before training")
    productivity_after = Column(Float, comment="Productivity 30 days after training")
    quality_score_before = Column(Float, comment="Quality score before training")
    quality_score_after = Column(Float, comment="Quality score after training")

    # Impact Metrics
    productivity_improvement = Column(Float, comment="Productivity improvement (%)")
    quality_improvement = Column(Float, comment="Quality improvement (%)")
    overall_impact_score = Column(Float, comment="Overall training impact score")
    roi_estimate = Column(Float, comment="Estimated return on investment")

    # Follow-up
    follow_up_date = Column(DateTime(timezone=True), comment="Follow-up assessment date")
    follow_up_notes = Column(Text, comment="Follow-up assessment notes")
    additional_training_needed = Column(Boolean, default=False)

    created_at = Column(DateTime(timezone=True), server_default=func.now())

    def calculate_training_impact(self):
        """Calculate training impact metrics."""
        if self.productivity_before and self.productivity_before > 0:
            self.productivity_improvement = round(
                ((self.productivity_after - self.productivity_before) / self.productivity_before) * 100, 2
            )

        if self.quality_score_before and self.quality_score_before > 0:
            self.quality_improvement = round(
                ((self.quality_score_after - self.quality_score_before) / self.quality_score_before) * 100, 2
            )

        # Overall impact score (weighted average)
        self.overall_impact_score = round(
            (self.productivity_improvement * 0.6 + self.quality_improvement * 0.4), 2
        )

        # ROI estimate (simplified)
        self.roi_estimate = round(self.overall_impact_score * 1.5, 2)

    def to_dict(self):
        """Convert model to dictionary."""
        return {
            'id': self.id,
            'worker': {
                'id': self.worker_id,
                'name': self.worker_name
            },
            'training': {
                'date': self.training_date.isoformat() if self.training_date else None,
                'type': self.training_type,
                'duration_hours': self.training_duration,
                'trainer': self.trainer_name,
                'location': self.training_location,
                'modules': eval(self.training_modules) if self.training_modules else [],
                'certification_earned': self.certification_earned
            },
            'performance_before': {
                'productivity': self.productivity_before,
                'quality_score': self.quality_score_before
            },
            'performance_after': {
                'productivity': self.productivity_after,
                'quality_score': self.quality_score_after
            },
            'impact': {
                'productivity_improvement': self.productivity_improvement,
                'quality_improvement': self.quality_improvement,
                'overall_score': self.overall_impact_score,
                'roi_estimate': self.roi_estimate
            },
            'follow_up': {
                'date': self.follow_up_date.isoformat() if self.follow_up_date else None,
                'notes': self.follow_up_notes,
                'additional_training_needed': self.additional_training_needed
            },
            'created_at': self.created_at.isoformat() if self.created_at else None
        }

    def __repr__(self):
        return f"<TrainingRecord(id={self.id}, worker='{self.worker_name}', type='{self.training_type}')>"


class LaborCostAnalysis(Base):
    """
    Model for tracking and analyzing labor costs.

    Provides cost analysis at worker, team, and estate levels.
    """
    __tablename__ = "labor_cost_analysis"

    id = Column(Integer, primary_key=True, index=True)
    analysis_date = Column(DateTime(timezone=True), nullable=False, index=True)
    estate_id = Column(Integer, nullable=False, index=True)
    period_type = Column(String(20), nullable=False, comment="daily, weekly, monthly")

    # Cost Metrics
    total_labor_cost = Column(Float, nullable=False, default=0.0, comment="Total labor cost")
    total_tbs_produced = Column(Float, nullable=False, default=0.0, comment="Total TBS produced")
    cost_per_kg = Column(Float, comment="Labor cost per kg TBS")
    cost_per_worker = Column(Float, comment="Average cost per worker")
    overtime_cost = Column(Float, default=0.0, comment="Overtime cost")

    # Efficiency Metrics
    labor_efficiency_score = Column(Float, comment="Labor efficiency score")
    productivity_cost_ratio = Column(Float, comment="Productivity to cost ratio")
    value_generated_per_cost = Column(Float, comment="Value generated per unit cost")

    # Comparison Metrics
    vs_budget = Column(Float, comment="Variance from budget (%)")
    vs_previous_period = Column(Float, comment="Change vs previous period (%)")
    vs_industry_benchmark = Column(Float, comment="Performance vs industry benchmark (%)")

    # Breakdown by Category
    regular_wages = Column(Float, default=0.0, comment="Regular wages")
    overtime_wages = Column(Float, default=0.0, comment="Overtime wages")
    benefits_cost = Column(Float, default=0.0, comment="Benefits and insurance")
    training_cost = Column(Float, default=0.0, comment="Training costs")
    recruitment_cost = Column(Float, default=0.0, comment="Recruitment costs")

    # Optimization Opportunities
    cost_optimization_potential = Column(Float, comment="Potential cost savings")
    efficiency_improvement_potential = Column(Float, comment="Potential efficiency gain")
    recommendations = Column(Text, comment="Cost optimization recommendations")

    created_at = Column(DateTime(timezone=True), server_default=func.now())

    def calculate_cost_metrics(self):
        """Calculate cost-related metrics."""
        if self.total_tbs_produced and self.total_tbs_produced > 0:
            self.cost_per_kg = round(self.total_labor_cost / self.total_tbs_produced, 4)

        # Calculate labor efficiency score (simplified)
        # Higher score = better efficiency (lower cost per kg)
        if self.cost_per_kg:
            self.labor_efficiency_score = round(max(0, 100 - (self.cost_per_kg * 10)), 2)

    def to_dict(self):
        """Convert model to dictionary."""
        return {
            'id': self.id,
            'analysis_date': self.analysis_date.isoformat() if self.analysis_date else None,
            'estate_id': self.estate_id,
            'period_type': self.period_type,
            'cost_metrics': {
                'total_labor_cost': self.total_labor_cost,
                'total_tbs_produced': self.total_tbs_produced,
                'cost_per_kg': self.cost_per_kg,
                'cost_per_worker': self.cost_per_worker,
                'overtime_cost': self.overtime_cost
            },
            'efficiency_metrics': {
                'labor_efficiency_score': self.labor_efficiency_score,
                'productivity_cost_ratio': self.productivity_cost_ratio,
                'value_per_cost': self.value_generated_per_cost
            },
            'comparisons': {
                'vs_budget': self.vs_budget,
                'vs_previous_period': self.vs_previous_period,
                'vs_benchmark': self.vs_industry_benchmark
            },
            'cost_breakdown': {
                'regular_wages': self.regular_wages,
                'overtime_wages': self.overtime_wages,
                'benefits': self.benefits_cost,
                'training': self.training_cost,
                'recruitment': self.recruitment_cost
            },
            'optimization': {
                'cost_potential': self.cost_optimization_potential,
                'efficiency_potential': self.efficiency_improvement_potential,
                'recommendations': self.recommendations
            },
            'created_at': self.created_at.isoformat() if self.created_at else None
        }

    def __repr__(self):
        return f"<LaborCostAnalysis(id={self.id}, estate_id={self.estate_id}, cost_per_kg={self.cost_per_kg})>"
