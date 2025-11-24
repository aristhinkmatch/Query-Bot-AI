from sqlalchemy import Column, Integer, String, DateTime, Text, Float, DECIMAL
from sqlalchemy.sql import func
from sqlalchemy.ext.declarative import declarative_base

try:
    # Relative import for package usage
    from .database import Base
except ImportError:
    # Absolute import for standalone execution
    from database import Base

class Query(Base):
    __tablename__ = "queries"

    id = Column(Integer, primary_key=True, index=True)
    natural_language_query = Column(Text, nullable=False)
    generated_sql = Column(Text)
    result = Column(Text)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

class AnalyticsResult(Base):
    __tablename__ = "analytics_results"

    id = Column(Integer, primary_key=True, index=True)
    query_id = Column(Integer, index=True)
    analysis_type = Column(String(50))
    result_data = Column(Text)
    visualization_url = Column(String(500))
    created_at = Column(DateTime(timezone=True), server_default=func.now())

# Palm Plantation Domain Models
class PlantationEstate(Base):
    __tablename__ = "plantation_estates"
    
    id = Column(Integer, primary_key=True, index=True)
    estate_code = Column(String(10), unique=True, nullable=False, index=True)
    estate_name = Column(String(200), nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())

class PlantationProduction(Base):
    __tablename__ = "plantation_production"
    
    id = Column(Integer, primary_key=True, index=True)
    production_date = Column(DateTime(timezone=True), nullable=False, index=True)
    estate_id = Column(Integer, nullable=False, index=True)
    
    # TBS Sources (domain: Produksi)
    tbs_receive = Column(Float, nullable=False, default=0.0)
    tbs_home_ground = Column(Float, nullable=False, default=0.0)
    tbs_third_party = Column(Float, nullable=False, default=0.0)
    tbs_plasma = Column(Float, nullable=False, default=0.0)
    
    # Processing Output (domain: Produksi)
    ffb_process = Column(Float, nullable=False, default=0.0)
    cpo_produce = Column(Float, nullable=False, default=0.0)
    pk_produce = Column(Float, nullable=False, default=0.0)
    
    # Monthly Budgets (domain: Biaya & Efisiensi)
    ffb_budget = Column(Float, nullable=False, default=0.0)
    cpo_budget = Column(Float, nullable=False, default=0.0)
    pk_budget = Column(Float, nullable=False, default=0.0)
    
    # Calculated Performance Metrics
    tbs_efficiency = Column(Float)  # FFB_Process / TBS_Receive
    cpo_yield = Column(Float)       # CPO_Produce / FFB_Process
    pk_yield = Column(Float)        # PK_Produce / FFB_Process
    budget_achievement_ffb = Column(Float)  # FFB_Process / FFB_Budget
    budget_achievement_cpo = Column(Float)  # CPO_Produce / CPO_Budget
    budget_achievement_pk = Column(Float)   # PK_Produce / PK_Budget
    
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    
    # Relationships
    estate = Column(String(10), nullable=False)  # For backward compatibility

class BSPDomainMetrics(Base):
    __tablename__ = "bsp_domain_metrics"
    
    id = Column(Integer, primary_key=True, index=True)
    production_date = Column(DateTime(timezone=True), nullable=False, index=True)
    estate_id = Column(Integer, nullable=False, index=True)
    
    # BSP Domain Classifications
    domain_type = Column(String(50), nullable=False)  # 'produksi', 'biaya_efisiensi', 'sdm_lapangan', 'peta_lahan', 'irigasi_cuaca', 'laporan', 'beranda'
    metric_category = Column(String(100), nullable=False)
    metric_name = Column(String(200), nullable=False)
    metric_value = Column(Float, nullable=False)
    unit = Column(String(20), nullable=False)
    benchmark_value = Column(Float)
    target_value = Column(Float)
    status = Column(String(20), default='normal')  # 'normal', 'warning', 'critical'
    
    # Indonesian Domain Context
    domain_description = Column(Text)
    metric_description_id = Column(Text)
    
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())

class CrossDomainAnalytics(Base):
    __tablename__ = "cross_domain_analytics"
    
    id = Column(Integer, primary_key=True, index=True)
    analysis_date = Column(DateTime(timezone=True), nullable=False, index=True)
    estate_id = Column(Integer, nullable=False, index=True)
    
    # Cross-domain correlation analysis
    analysis_type = Column(String(100), nullable=False)  # 'production_cost', 'productivity_efficiency', etc.
    domains_involved = Column(String(200), nullable=False)  # JSON string of domain IDs
    correlation_coefficient = Column(Float)
    insight_text = Column(Text)
    recommendation_text = Column(Text)
    
    # Business impact metrics
    potential_savings = Column(Float, default=0.0)
    potential_revenue_increase = Column(Float, default=0.0)
    efficiency_improvement = Column(Float, default=0.0)
    
    created_at = Column(DateTime(timezone=True), server_default=func.now())

# BSP Domain Knowledge Base for RAG
class DomainKnowledge(Base):
    __tablename__ = "domain_knowledge"
    
    id = Column(Integer, primary_key=True, index=True)
    domain_type = Column(String(50), nullable=False, index=True)
    keyword = Column(String(200), nullable=False, index=True)
    context = Column(Text, nullable=False)
    response_template = Column(Text)
    domain_expertise_level = Column(Integer, default=1)  # 1-5 scale
    
    # Indonesian language support
    keyword_id = Column(String(200))
    context_id = Column(Text)
    response_template_id = Column(Text)
    
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())