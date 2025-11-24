from sqlalchemy import Column, Integer, String, DateTime, Float, ForeignKey, Text
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from database import Base

class YieldEfficiency(Base):
    """
    Yield Efficiency model for tracking CPO and PK extraction rates.

    This model stores yield efficiency metrics, benchmarks, and quality indicators
    for optimizing palm oil extraction processes.
    """
    __tablename__ = "yield_efficiency"

    id = Column(Integer, primary_key=True, index=True)
    production_date = Column(DateTime(timezone=True), nullable=False, index=True)
    estate_id = Column(Integer, nullable=False, index=True)
    company_code = Column(String(10), nullable=False, index=True)
    company_name = Column(String(200), nullable=False)

    # Raw Production Data
    tbs_receive = Column(Float, nullable=False, default=0.0, comment="Total TBS received")
    ffb_process = Column(Float, nullable=False, default=0.0, comment="Fresh Fruit Bunches processed")
    cpo_produce = Column(Float, nullable=False, default=0.0, comment="Crude Palm Oil produced")
    pk_produce = Column(Float, nullable=False, default=0.0, comment="Palm Kernel produced")

    # Yield Efficiency Ratios
    tbs_efficiency = Column(Float, comment="FFB_Process / TBS_Receive ratio")
    cpo_yield = Column(Float, comment="CPO_Produce / FFB_Process ratio (target: 18-23%)")
    pk_yield = Column(Float, comment="PK_Produce / FFB_Process ratio (target: 2-5%)")
    total_oil_yield = Column(Float, comment="CPO_Yield + PK_Yield combined")

    # Quality Indicators
    ripeness_level = Column(String(20), comment="Ripeness assessment: overripe, ripe, underripe")
    fruit_size = Column(String(20), comment="Fruit size: large, medium, small")
    disease_factor = Column(Float, comment="Disease impact factor (0.0-1.0)")
    processing_delay_hours = Column(Float, comment="Hours between harvest and processing")

    # TBS Source Breakdown
    tbs_home_ground = Column(Float, comment="TBS from own plantations")
    tbs_third_party = Column(Float, comment="TBS from third-party suppliers")
    tbs_plasma = Column(Float, comment="TBS from plasma farmers")

    # Benchmarking
    benchmark_cpo_yield = Column(Float, comment="Expected CPO yield for this period")
    benchmark_pk_yield = Column(Float, comment="Expected PK yield for this period")
    variance_cpo = Column(Float, comment="CPO yield variance from benchmark")
    variance_pk = Column(Float, comment="PK yield variance from benchmark")

    # Efficiency Factors
    extraction_rate = Column(Float, comment="Overall extraction rate")
    loss_percentage = Column(Float, comment="Percentage of oil lost in processing")
    quality_score = Column(Float, comment="Overall quality score (0-100)")

    # Processing Parameters
    processing_temperature = Column(Float, comment="Processing temperature (°C)")
    processing_time_minutes = Column(Float, comment="Total processing time")
    moisture_content = Column(Float, comment="Moisture content in fruit")

    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())

    # Relationships
    # estate = relationship("PlantationEstate", back_populates="yield_efficiency_records")

    def calculate_yield_metrics(self):
        """Calculate all yield efficiency metrics."""
        # Calculate basic yields
        if self.ffb_process > 0:
            self.cpo_yield = round(self.cpo_produce / self.ffb_process, 4)
            self.pk_yield = round(self.pk_produce / self.ffb_process, 4)
            self.total_oil_yield = round(self.cpo_yield + self.pk_yield, 4)
        else:
            self.cpo_yield = 0.0
            self.pk_yield = 0.0
            self.total_oil_yield = 0.0

        # Calculate TBS efficiency
        if self.tbs_receive > 0:
            self.tbs_efficiency = round(self.ffb_process / self.tbs_receive, 4)
        else:
            self.tbs_efficiency = 0.0

        # Calculate variance from benchmarks
        if self.benchmark_cpo_yield:
            self.variance_cpo = round(self.cpo_yield - self.benchmark_cpo_yield, 4)
        if self.benchmark_pk_yield:
            self.variance_pk = round(self.pk_yield - self.benchmark_pk_yield, 4)

        # Calculate overall metrics
        if self.tbs_receive > 0:
            total_produced = self.cpo_produce + self.pk_produce
            self.extraction_rate = round((total_produced / self.tbs_receive) * 100, 2)
            total_expected = self.tbs_receive * 0.25  # Expected 25% total oil extraction
            self.loss_percentage = round(((total_expected - total_produced) / total_expected) * 100, 2)
        else:
            self.extraction_rate = 0.0
            self.loss_percentage = 0.0

        # Calculate quality score
        self.calculate_quality_score()

    def calculate_quality_score(self):
        """Calculate overall quality score based on multiple factors."""
        score = 0.0

        # CPO yield score (40% weight)
        if 0.18 <= self.cpo_yield <= 0.23:
            score += 40
        elif 0.16 <= self.cpo_yield < 0.18 or 0.23 < self.cpo_yield <= 0.25:
            score += 30
        else:
            score += 15

        # PK yield score (20% weight)
        if 0.04 <= self.pk_yield <= 0.06:
            score += 20
        elif 0.03 <= self.pk_yield < 0.04 or 0.06 < self.pk_yield <= 0.07:
            score += 15
        else:
            score += 8

        # Processing efficiency (20% weight)
        if self.processing_delay_hours <= 6:
            score += 20
        elif self.processing_delay_hours <= 12:
            score += 15
        else:
            score += 8

        # Disease factor (10% weight)
        if self.disease_factor <= 0.05:
            score += 10
        elif self.disease_factor <= 0.1:
            score += 7
        else:
            score += 3

        # TBS quality (10% weight)
        if self.tbs_efficiency >= 0.85:
            score += 10
        elif self.tbs_efficiency >= 0.75:
            score += 7
        else:
            score += 4

        self.quality_score = score

    def get_cpo_status(self):
        """Get CPO yield status based on benchmarks."""
        if self.cpo_yield >= 0.20:
            return "excellent"
        elif self.cpo_yield >= 0.18:
            return "good"
        elif self.cpo_yield >= 0.16:
            return "warning"
        else:
            return "critical"

    def get_pk_status(self):
        """Get PK yield status based on benchmarks."""
        if self.pk_yield >= 0.05:
            return "excellent"
        elif self.pk_yield >= 0.045:
            return "good"
        elif self.pk_yield >= 0.04:
            return "warning"
        else:
            return "critical"

    def get_yield_insights(self):
        """Get insights about yield performance."""
        insights = []

        # CPO insights
        if self.cpo_yield < 0.18:
            insights.append(f"CPO yield below target: {self.cpo_yield:.2%} (target: 18-23%)")
        elif self.cpo_yield > 0.23:
            insights.append(f"CPO yield above optimal: {self.cpo_yield:.2%} (check for quality issues)")

        # PK insights
        if self.pk_yield < 0.04:
            insights.append(f"PK yield below target: {self.pk_yield:.2%} (target: 4-6%)")
        elif self.pk_yield > 0.06:
            insights.append(f"PK yield above optimal: {self.pk_yield:.2%} (possible quality variance)")

        # Processing delay insights
        if self.processing_delay_hours and self.processing_delay_hours > 8:
            insights.append(f"Processing delay: {self.processing_delay_hours:.1f}h (target: <6h)")

        # Disease insights
        if self.disease_factor and self.disease_factor > 0.1:
            insights.append(f"High disease factor: {self.disease_factor:.2%}")

        # Third-party TBS insight
        if self.tbs_third_party and self.tbs_receive > 0:
            third_party_pct = (self.tbs_third_party / self.tbs_receive) * 100
            if third_party_pct > 50:
                insights.append(f"High third-party TBS: {third_party_pct:.1f}% (monitor quality)")

        return insights

    def to_dict(self):
        """Convert model to dictionary."""
        return {
            'id': self.id,
            'production_date': self.production_date.isoformat() if self.production_date else None,
            'estate_id': self.estate_id,
            'company_code': self.company_code,
            'company_name': self.company_name,
            'production': {
                'tbs_receive': self.tbs_receive,
                'ffb_process': self.ffb_process,
                'cpo_produce': self.cpo_produce,
                'pk_produce': self.pk_produce
            },
            'yields': {
                'cpo_yield': self.cpo_yield,
                'pk_yield': self.pk_yield,
                'total_oil_yield': self.total_oil_yield,
                'tbs_efficiency': self.tbs_efficiency
            },
            'status': {
                'cpo': self.get_cpo_status(),
                'pk': self.get_pk_status()
            },
            'benchmarks': {
                'cpo': self.benchmark_cpo_yield,
                'pk': self.benchmark_pk_yield,
                'variance_cpo': self.variance_cpo,
                'variance_pk': self.variance_pk
            },
            'quality': {
                'quality_score': self.quality_score,
                'extraction_rate': self.extraction_rate,
                'loss_percentage': self.loss_percentage
            },
            'processing': {
                'delay_hours': self.processing_delay_hours,
                'temperature': self.processing_temperature,
                'time_minutes': self.processing_time_minutes,
                'moisture_content': self.moisture_content
            },
            'insights': self.get_yield_insights(),
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None
        }

    def __repr__(self):
        return f"<YieldEfficiency(id={self.id}, date='{self.production_date.date()}', cpo_yield={self.cpo_yield:.2%}, pk_yield={self.pk_yield:.2%})>"
