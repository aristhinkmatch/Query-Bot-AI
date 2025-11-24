from sqlalchemy import Column, Integer, String, DateTime, Float, ForeignKey, Text
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func

try:
    from .database import Base
except ImportError:
    from database import Base

class BudgetTracking(Base):
    """
    Budget Tracking model for monitoring budget vs actual performance.

    This model stores budget allocations and actual production values
    for variance analysis and performance tracking.
    """
    __tablename__ = "budget_tracking"

    id = Column(Integer, primary_key=True, index=True)
    production_date = Column(DateTime(timezone=True), nullable=False, index=True)
    company_code = Column(String(10), nullable=False, index=True)
    company_name = Column(String(200), nullable=False)

    # Budget Allocations (monthly or daily budgets)
    ffb_budget = Column(Float, nullable=False, default=0.0, comment="FFB budget allocation")
    cpo_budget = Column(Float, nullable=False, default=0.0, comment="CPO budget allocation")
    pk_budget = Column(Float, nullable=False, default=0.0, comment="PK budget allocation")

    # Actual Production
    ffb_actual = Column(Float, nullable=False, default=0.0, comment="Actual FFB processed")
    cpo_actual = Column(Float, nullable=False, default=0.0, comment="Actual CPO produced")
    pk_actual = Column(Float, nullable=False, default=0.0, comment="Actual PK produced")

    # Calculated Performance Metrics
    ffb_achievement_percentage = Column(Float, comment="FFB achievement: (Actual/Budget)*100")
    cpo_achievement_percentage = Column(Float, comment="CPO achievement: (Actual/Budget)*100")
    pk_achievement_percentage = Column(Float, comment="PK achievement: (Actual/Budget)*100")

    # Variance Analysis
    ffb_variance = Column(Float, comment="FFB variance: Actual - Budget")
    cpo_variance = Column(Float, comment="CPO variance: Actual - Budget")
    pk_variance = Column(Float, comment="PK variance: Actual - Budget")

    ffb_variance_percentage = Column(Float, comment="FFB variance as percentage")
    cpo_variance_percentage = Column(Float, comment="CPO variance as percentage")
    pk_variance_percentage = Column(Float, comment="PK variance as percentage")

    # Additional Context
    budget_period = Column(String(20), comment="Budget period (monthly, weekly, daily)")
    notes = Column(Text, comment="Additional notes or comments")
    created_by = Column(String(100), comment="User who created this record")

    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())

    def calculate_performance_metrics(self):
        """Calculate all performance metrics from budget and actual values."""
        # Calculate achievements
        if self.ffb_budget > 0:
            self.ffb_achievement_percentage = round((self.ffb_actual / self.ffb_budget) * 100, 2)
        else:
            self.ffb_achievement_percentage = 0.0

        if self.cpo_budget > 0:
            self.cpo_achievement_percentage = round((self.cpo_actual / self.cpo_budget) * 100, 2)
        else:
            self.cpo_achievement_percentage = 0.0

        if self.pk_budget > 0:
            self.pk_achievement_percentage = round((self.pk_actual / self.pk_budget) * 100, 2)
        else:
            self.pk_achievement_percentage = 0.0

        # Calculate variances
        self.ffb_variance = round(self.ffb_actual - self.ffb_budget, 2)
        self.cpo_variance = round(self.cpo_actual - self.cpo_budget, 2)
        self.pk_variance = round(self.pk_actual - self.pk_budget, 2)

        # Calculate variance percentages
        if self.ffb_budget > 0:
            self.ffb_variance_percentage = round((self.ffb_variance / self.ffb_budget) * 100, 2)
        else:
            self.ffb_variance_percentage = 0.0

        if self.cpo_budget > 0:
            self.cpo_variance_percentage = round((self.cpo_variance / self.cpo_budget) * 100, 2)
        else:
            self.cpo_variance_percentage = 0.0

        if self.pk_budget > 0:
            self.pk_variance_percentage = round((self.pk_variance / self.pk_budget) * 100, 2)
        else:
            self.pk_variance_percentage = 0.0

    def get_status(self) -> str:
        """Get overall budget status based on achievements."""
        avg_achievement = (
            (self.ffb_achievement_percentage or 0) +
            (self.cpo_achievement_percentage or 0) +
            (self.pk_achievement_percentage or 0)
        ) / 3

        if avg_achievement >= 95:
            return 'excellent'
        elif avg_achievement >= 90:
            return 'good'
        elif avg_achievement >= 80:
            return 'warning'
        else:
            return 'critical'

    def get_variance_severity(self) -> str:
        """Get variance severity level."""
        max_variance_pct = max(
            abs(self.ffb_variance_percentage or 0),
            abs(self.cpo_variance_percentage or 0),
            abs(self.pk_variance_percentage or 0)
        )

        if max_variance_pct >= 20:
            return 'critical'
        elif max_variance_pct >= 15:
            return 'warning'
        elif max_variance_pct >= 10:
            return 'moderate'
        else:
            return 'low'

    def to_dict(self):
        """Convert model to dictionary."""
        return {
            'id': self.id,
            'production_date': self.production_date.isoformat() if self.production_date else None,
            'company_code': self.company_code,
            'company_name': self.company_name,
            'budget': {
                'ffb': self.ffb_budget,
                'cpo': self.cpo_budget,
                'pk': self.pk_budget
            },
            'actual': {
                'ffb': self.ffb_actual,
                'cpo': self.cpo_actual,
                'pk': self.pk_actual
            },
            'achievement_percentage': {
                'ffb': self.ffb_achievement_percentage,
                'cpo': self.cpo_achievement_percentage,
                'pk': self.pk_achievement_percentage
            },
            'variance': {
                'ffb': {
                    'absolute': self.ffb_variance,
                    'percentage': self.ffb_variance_percentage
                },
                'cpo': {
                    'absolute': self.cpo_variance,
                    'percentage': self.cpo_variance_percentage
                },
                'pk': {
                    'absolute': self.pk_variance,
                    'percentage': self.pk_variance_percentage
                }
            },
            'status': self.get_status(),
            'variance_severity': self.get_variance_severity(),
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None
        }

    def __repr__(self):
        return f"<BudgetTracking(id={self.id}, date='{self.production_date.date()}', company='{self.company_code}')>"
