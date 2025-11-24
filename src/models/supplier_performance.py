"""
Supplier Performance Model - Task 4
Palm Plantation Intelligence System

This model tracks third-party supplier performance metrics, quality indicators,
delivery reliability, and cost analysis for TBS procurement optimization.
"""

from sqlalchemy import Column, Integer, String, DateTime, Float, Boolean, Text
from sqlalchemy.sql import func
from database import Base

class SupplierPerformance(Base):
    """
    Model for tracking third-party TBS supplier performance.

    This model stores comprehensive supplier metrics including quality,
    reliability, cost, and delivery performance to optimize sourcing decisions.
    """
    __tablename__ = "supplier_performance"

    id = Column(Integer, primary_key=True, index=True)
    production_date = Column(DateTime(timezone=True), nullable=False, index=True)
    estate_id = Column(Integer, nullable=False, index=True)

    # Supplier Identification
    supplier_name = Column(String(200), nullable=False, index=True)
    supplier_code = Column(String(50), nullable=False, index=True)
    supplier_type = Column(String(50), nullable=False)  # 'third_party', 'plasma', 'contractor'

    # Delivery Metrics
    tbs_delivered = Column(Float, nullable=False, default=0.0, comment="TBS delivered (kg)")
    tbs_ordered = Column(Float, nullable=False, default=0.0, comment="TBS ordered (kg)")
    delivery_compliance = Column(Float, comment="Actual/Ordered delivery ratio")
    delivery_delay_hours = Column(Float, comment="Delay in delivery (hours)")
    on_time_delivery = Column(Boolean, comment="True if delivered on time")

    # Quality Metrics
    cpo_yield = Column(Float, comment="CPO yield from this supplier's TBS")
    pk_yield = Column(Float, comment="PK yield from this supplier's TBS")
    average_fruit_size = Column(String(20), comment="Fruit size category")
    ripeness_compliance = Column(Float, comment="Percentage of fruit at optimal ripeness")
    disease_factor = Column(Float, comment="Disease impact factor (0.0-1.0)")
    moisture_content = Column(Float, comment="Moisture content percentage")

    # Cost Metrics
    cost_per_kg = Column(Float, nullable=False, default=0.0, comment="Cost per kg TBS")
    total_cost = Column(Float, comment="Total cost for delivery")
    payment_terms = Column(String(100), comment="Payment terms")
    price_premium = Column(Float, comment="Premium over base price (%)")

    # Reliability Metrics
    deliveries_count = Column(Integer, default=0, comment="Number of deliveries")
    missed_deliveries = Column(Integer, default=0, comment="Number of missed deliveries")
    partial_deliveries = Column(Integer, default=0, comment="Number of partial deliveries")
    quality_complaints = Column(Integer, default=0, comment="Number of quality complaints")
    reliability_score = Column(Float, comment="Overall reliability score (0-100)")

    # Performance Tracking
    performance_rating = Column(String(20), default='unknown')  # 'excellent', 'good', 'average', 'poor'
    quality_score = Column(Float, comment="Quality score (0-100)")
    service_score = Column(Float, comment="Service score (0-100)")
    value_score = Column(Float, comment="Value score (0-100)")

    # Risk Assessment
    risk_level = Column(String(20), default='medium')  # 'low', 'medium', 'high', 'critical'
    risk_factors = Column(Text, comment="JSON string of risk factors")
    dependency_percentage = Column(Float, comment="Percentage of total supply from this supplier")

    # Comparison Metrics
    benchmark_cpo_yield = Column(Float, comment="Expected CPO yield benchmark")
    benchmark_pk_yield = Column(Float, comment="Expected PK yield benchmark")
    variance_cpo = Column(Float, comment="CPO yield variance from benchmark")
    variance_pk = Column(Float, comment="PK yield variance from benchmark")
    performance_vs_benchmark = Column(Float, comment="Overall performance vs benchmark")

    # Comments and Notes
    delivery_notes = Column(Text, comment="Delivery-related notes")
    quality_notes = Column(Text, comment="Quality-related notes")
    general_notes = Column(Text, comment="General performance notes")

    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())

    def calculate_delivery_compliance(self):
        """Calculate delivery compliance percentage."""
        if self.tbs_ordered <= 0:
            self.delivery_compliance = 0.0
            return 0.0
        compliance = (self.tbs_delivered / self.tbs_ordered) * 100
        self.delivery_compliance = round(compliance, 2)
        return self.delivery_compliance

    def calculate_reliability_score(self):
        """Calculate overall reliability score based on delivery and quality metrics."""
        score = 0.0

        # Delivery reliability (40% weight)
        if self.deliveries_count and self.deliveries_count > 0:
            missed = self.missed_deliveries or 0
            delivery_success = (self.deliveries_count - missed) / self.deliveries_count
            score += delivery_success * 40
        else:
            score += 0

        # Quality performance (30% weight)
        if self.quality_score:
            score += (self.quality_score / 100) * 30
        else:
            score += 15  # neutral

        # On-time delivery (20% weight)
        if self.on_time_delivery:
            score += 20
        else:
            score += 0

        # Complaints (10% weight - negative impact)
        if self.deliveries_count and self.deliveries_count > 0:
            complaints = self.quality_complaints or 0
            complaint_rate = complaints / self.deliveries_count
            score += max(0, 10 - (complaint_rate * 10))

        self.reliability_score = round(score, 2)
        return self.reliability_score

    def calculate_performance_rating(self):
        """Calculate performance rating based on multiple factors."""
        if not self.reliability_score or self.reliability_score == 0:
            self.calculate_reliability_score()

        # Handle case where reliability_score is still None or 0
        if not self.reliability_score or self.reliability_score == 0:
            self.performance_rating = 'unknown'
            return self.performance_rating

        if self.reliability_score >= 90:
            self.performance_rating = 'excellent'
        elif self.reliability_score >= 80:
            self.performance_rating = 'good'
        elif self.reliability_score >= 65:
            self.performance_rating = 'average'
        elif self.reliability_score >= 50:
            self.performance_rating = 'poor'
        else:
            self.performance_rating = 'critical'

        return self.performance_rating

    def assess_risk_level(self):
        """Assess risk level based on various factors."""
        risk_score = 0

        # Dependency risk
        if self.dependency_percentage and self.dependency_percentage > 40:
            risk_score += 3
        elif self.dependency_percentage and self.dependency_percentage > 25:
            risk_score += 2
        elif self.dependency_percentage and self.dependency_percentage > 10:
            risk_score += 1

        # Delivery reliability risk
        if self.deliveries_count > 0:
            miss_rate = self.missed_deliveries / self.deliveries_count
            if miss_rate > 0.2:
                risk_score += 3
            elif miss_rate > 0.1:
                risk_score += 2
            elif miss_rate > 0.05:
                risk_score += 1

        # Quality risk
        if self.quality_score and self.quality_score < 60:
            risk_score += 2
        elif self.quality_score and self.quality_score < 75:
            risk_score += 1

        # Disease factor risk
        if self.disease_factor and self.disease_factor > 0.15:
            risk_score += 2
        elif self.disease_factor and self.disease_factor > 0.1:
            risk_score += 1

        # Set risk level
        if risk_score >= 7:
            self.risk_level = 'critical'
        elif risk_score >= 5:
            self.risk_level = 'high'
        elif risk_score >= 3:
            self.risk_level = 'medium'
        else:
            self.risk_level = 'low'

        return self.risk_level

    def calculate_variance_from_benchmark(self):
        """Calculate yield variance from benchmarks."""
        if self.benchmark_cpo_yield and self.cpo_yield:
            self.variance_cpo = round(self.cpo_yield - self.benchmark_cpo_yield, 4)

        if self.benchmark_pk_yield and self.pk_yield:
            self.variance_pk = round(self.pk_yield - self.benchmark_pk_yield, 4)

        return {
            'cpo_variance': self.variance_cpo,
            'pk_variance': self.variance_pk
        }

    def calculate_overall_performance(self):
        """Calculate overall performance score."""
        self.calculate_reliability_score()
        self.calculate_performance_rating()
        self.assess_risk_level()
        self.calculate_variance_from_benchmark()

        # Calculate overall performance vs benchmark
        if self.reliability_score and self.benchmark_cpo_yield:
            # Compare actual CPO yield to benchmark
            if self.cpo_yield and self.benchmark_cpo_yield:
                yield_performance = (self.cpo_yield / self.benchmark_cpo_yield) * 100
                self.performance_vs_benchmark = round(yield_performance, 2)
            else:
                self.performance_vs_benchmark = 0.0

        return {
            'reliability_score': self.reliability_score,
            'performance_rating': self.performance_rating,
            'risk_level': self.risk_level,
            'performance_vs_benchmark': self.performance_vs_benchmark
        }

    def to_dict(self):
        """Convert model to dictionary."""
        return {
            'id': self.id,
            'production_date': self.production_date.isoformat() if self.production_date else None,
            'estate_id': self.estate_id,
            'supplier': {
                'name': self.supplier_name,
                'code': self.supplier_code,
                'type': self.supplier_type
            },
            'delivery': {
                'tbs_delivered': self.tbs_delivered,
                'tbs_ordered': self.tbs_ordered,
                'delivery_compliance': self.delivery_compliance,
                'delivery_delay_hours': self.delivery_delay_hours,
                'on_time_delivery': self.on_time_delivery
            },
            'quality': {
                'cpo_yield': self.cpo_yield,
                'pk_yield': self.pk_yield,
                'average_fruit_size': self.average_fruit_size,
                'ripeness_compliance': self.ripeness_compliance,
                'disease_factor': self.disease_factor,
                'moisture_content': self.moisture_content,
                'quality_score': self.quality_score
            },
            'cost': {
                'cost_per_kg': self.cost_per_kg,
                'total_cost': self.total_cost,
                'payment_terms': self.payment_terms,
                'price_premium': self.price_premium
            },
            'reliability': {
                'deliveries_count': self.deliveries_count,
                'missed_deliveries': self.missed_deliveries,
                'partial_deliveries': self.partial_deliveries,
                'quality_complaints': self.quality_complaints,
                'reliability_score': self.reliability_score
            },
            'performance': {
                'performance_rating': self.performance_rating,
                'service_score': self.service_score,
                'value_score': self.value_score,
                'risk_level': self.risk_level,
                'dependency_percentage': self.dependency_percentage
            },
            'benchmarks': {
                'benchmark_cpo_yield': self.benchmark_cpo_yield,
                'benchmark_pk_yield': self.benchmark_pk_yield,
                'variance_cpo': self.variance_cpo,
                'variance_pk': self.variance_pk,
                'performance_vs_benchmark': self.performance_vs_benchmark
            },
            'notes': {
                'delivery_notes': self.delivery_notes,
                'quality_notes': self.quality_notes,
                'general_notes': self.general_notes
            },
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None
        }

    def __repr__(self):
        return f"<SupplierPerformance(id={self.id}, supplier='{self.supplier_name}', cpo_yield={self.cpo_yield:.2%}, reliability={self.reliability_score})>"
