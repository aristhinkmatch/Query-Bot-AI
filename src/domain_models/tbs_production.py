from sqlalchemy import Column, Integer, String, DateTime, Float, ForeignKey
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func

try:
    from .database import Base
except ImportError:
    from database import Base

class TBSProduction(Base):
    """
    TBS Production model for tracking Fresh Fruit Bunches (TBS) data
    from palm plantations including own plantations and third-party suppliers.
    """
    __tablename__ = "tbs_production"

    id = Column(Integer, primary_key=True, index=True)
    production_date = Column(DateTime(timezone=True), nullable=False, index=True)
    company_code = Column(String(10), nullable=False, index=True)
    company_name = Column(String(200), nullable=False)

    # TBS Sources (in kg)
    tbs_receive = Column(Float, nullable=False, default=0.0, comment="Total TBS received")
    tbs_home_ground = Column(Float, nullable=False, default=0.0, comment="TBS from own plantations")
    tbs_third_party = Column(Float, nullable=False, default=0.0, comment="TBS from third-party suppliers")

    # Processing Output
    ffb_process = Column(Float, nullable=False, default=0.0, comment="Fresh Fruit Bunches processed")
    cpo_produce = Column(Float, nullable=False, default=0.0, comment="Crude Palm Oil produced")
    pk_produce = Column(Float, nullable=False, default=0.0, comment="Palm Kernel produced")

    # Monthly Budgets
    ffb_budget = Column(Float, nullable=False, default=0.0, comment="FFB budget for the month")
    cpo_budget = Column(Float, nullable=False, default=0.0, comment="CPO budget for the month")
    pk_budget = Column(Float, nullable=False, default=0.0, comment="PK budget for the month")

    # Calculated Metrics
    tbs_efficiency = Column(Float, comment="FFB_Process / TBS_Receive ratio")
    cpo_yield = Column(Float, comment="CPO_Produce / FFB_Process ratio")
    pk_yield = Column(Float, comment="PK_Produce / FFB_Process ratio")

    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())

    def calculate_efficiency_metrics(self):
        """Calculate efficiency metrics from production data"""
        if self.tbs_receive > 0:
            self.tbs_efficiency = round(self.ffb_process / self.tbs_receive, 4)
        else:
            self.tbs_efficiency = 0.0

        if self.ffb_process > 0:
            self.cpo_yield = round(self.cpo_produce / self.ffb_process, 4)
            self.pk_yield = round(self.pk_produce / self.ffb_process, 4)
        else:
            self.cpo_yield = 0.0
            self.pk_yield = 0.0

    def get_total_own_tbs(self) -> float:
        """Get total TBS from own plantations (home ground)"""
        return self.tbs_home_ground

    def get_total_third_party_tbs(self) -> float:
        """Get total TBS from third-party suppliers"""
        return self.tbs_third_party

    def get_total_tbs(self) -> float:
        """Get total TBS received (own + third-party)"""
        return self.tbs_receive

    def to_dict(self):
        """Convert model to dictionary"""
        return {
            "id": self.id,
            "production_date": self.production_date.isoformat() if self.production_date else None,
            "company_code": self.company_code,
            "company_name": self.company_name,
            "tbs_receive": self.tbs_receive,
            "tbs_home_ground": self.tbs_home_ground,
            "tbs_third_party": self.tbs_third_party,
            "ffb_process": self.ffb_process,
            "cpo_produce": self.cpo_produce,
            "pk_produce": self.pk_produce,
            "tbs_efficiency": self.tbs_efficiency,
            "cpo_yield": self.cpo_yield,
            "pk_yield": self.pk_yield
        }
