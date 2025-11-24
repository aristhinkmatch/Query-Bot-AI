"""
Palm Plantation Data Ingestion Service
Handles loading and processing of palm plantation production data
with BSP domain mapping and analytics calculations.
"""

import pandas as pd
import logging
from datetime import datetime
from typing import List, Dict, Any
from sqlalchemy.orm import Session
from sqlalchemy import text
from .models import PlantationEstate, PlantationProduction, BSPDomainMetrics, DomainKnowledge
from .database import get_db

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class PalmPlantationDataIngestion:
    def __init__(self, db: Session):
        self.db = db
        self.estate_code = "1SBS"
        self.estate_name = "PT Bakrie Sumatera Plantation"
    
    def load_csv_data(self, csv_path: str) -> pd.DataFrame:
        """Load palm plantation production data from CSV"""
        try:
            # Load CSV with proper parsing for semicolon delimiter
            df = pd.read_csv(csv_path, sep=';', parse_dates=['RSDDT'])
            logger.info(f"Loaded {len(df)} records from {csv_path}")
            return df
        except Exception as e:
            logger.error(f"Error loading CSV: {str(e)}")
            raise
    
    def create_estate(self) -> PlantationEstate:
        """Create or get plantation estate"""
        # Check if estate exists
        estate = self.db.query(PlantationEstate).filter(
            PlantationEstate.estate_code == self.estate_code
        ).first()
        
        if not estate:
            estate = PlantationEstate(
                estate_code=self.estate_code,
                estate_name=self.estate_name
            )
            self.db.add(estate)
            self.db.commit()
            self.db.refresh(estate)
            logger.info(f"Created estate: {self.estate_name}")
        
        return estate
    
    def calculate_performance_metrics(self, row: pd.Series) -> Dict[str, float]:
        """Calculate performance metrics from production data"""
        metrics = {}
        
        # TBS Efficiency: FFB_Process / TBS_Receive
        if row['TBSReceive'] > 0:
            metrics['tbs_efficiency'] = row['FFB_Process'] / row['TBSReceive']
        else:
            metrics['tbs_efficiency'] = 0.0
        
        # CPO Yield: CPO_Produce / FFB_Process
        if row['FFB_Process'] > 0:
            metrics['cpo_yield'] = row['CPO_Produce'] / row['FFB_Process']
        else:
            metrics['cpo_yield'] = 0.0
        
        # PK Yield: PK_Produce / FFB_Process
        if row['FFB_Process'] > 0:
            metrics['pk_yield'] = row['PK_Produce'] / row['FFB_Process']
        else:
            metrics['pk_yield'] = 0.0
        
        # Budget Achievement Ratios
        if row['FFB_Budget'] > 0:
            metrics['budget_achievement_ffb'] = row['FFB_Process'] / row['FFB_Budget']
        else:
            metrics['budget_achievement_ffb'] = 0.0
        
        if row['CPO_Budget'] > 0:
            metrics['budget_achievement_cpo'] = row['CPO_Produce'] / row['CPO_Budget']
        else:
            metrics['budget_achievement_cpo'] = 0.0
        
        if row['PK_Budget'] > 0:
            metrics['budget_achievement_pk'] = row['PK_Produce'] / row['PK_Budget']
        else:
            metrics['budget_achievement_pk'] = 0.0
        
        return metrics
    
    def create_production_record(self, row: pd.Series, estate: PlantationEstate) -> PlantationProduction:
        """Create plantation production record from CSV row"""
        # Calculate performance metrics
        metrics = self.calculate_performance_metrics(row)
        
        production = PlantationProduction(
            production_date=row['RSDDT'],
            estate_id=estate.id,
            
            # TBS Sources
            tbs_receive=row['TBSReceive'],
            tbs_home_ground=row['TBSHomeGround'],
            tbs_third_party=row['TBSThirdParty'],
            tbs_plasma=0.0,  # As noted in documentation
            
            # Processing Output
            ffb_process=row['FFB_Process'],
            cpo_produce=row['CPO_Produce'],
            pk_produce=row['PK_Produce'],
            
            # Monthly Budgets
            ffb_budget=row['FFB_Budget'],
            cpo_budget=row['CPO_Budget'],
            pk_budget=row['PK_Budget'],
            
            # Calculated Metrics
            tbs_efficiency=metrics['tbs_efficiency'],
            cpo_yield=metrics['cpo_yield'],
            pk_yield=metrics['pk_yield'],
            budget_achievement_ffb=metrics['budget_achievement_ffb'],
            budget_achievement_cpo=metrics['budget_achievement_cpo'],
            budget_achievement_pk=metrics['budget_achievement_pk'],
            
            # Estate for backward compatibility
            estate=self.estate_code
        )
        
        return production
    
    def create_domain_metrics(self, row: pd.Series, estate: PlantationEstate) -> List[BSPDomainMetrics]:
        """Create BSP domain metrics from production data"""
        domain_metrics = []
        production_date = row['RSDDT']
        
        # Domain 1: Produksi (Production)
        production_metrics = [
            ("produksi", "yield_analysis", "Total TBS Received", row['TBSReceive'], "ton"),
            ("produksi", "yield_analysis", "TBS Home Ground", row['TBSHomeGround'], "ton"),
            ("produksi", "yield_analysis", "TBS Third Party", row['TBSThirdParty'], "ton"),
            ("produksi", "yield_analysis", "FFB Process", row['FFB_Process'], "ton"),
            ("produksi", "yield_analysis", "CPO Produce", row['CPO_Produce'], "ton"),
            ("produksi", "yield_analysis", "PK Produce", row['PK_Produce'], "ton"),
            ("produksi", "efficiency", "TBS Efficiency", row['FFB_Process'] / max(row['TBSReceive'], 1), "%"),
            ("produksi", "efficiency", "CPO Yield", row['CPO_Produce'] / max(row['FFB_Process'], 1), "%"),
            ("produksi", "efficiency", "PK Yield", row['PK_Produce'] / max(row['FFB_Process'], 1), "%"),
        ]
        
        # Domain 2: Biaya & Efisiensi (Cost & Efficiency)
        cost_metrics = [
            ("biaya_efisiensi", "budget_analysis", "FFB Budget", row['FFB_Budget'], "ton"),
            ("biaya_efisiensi", "budget_analysis", "CPO Budget", row['CPO_Budget'], "ton"),
            ("biaya_efisiensi", "budget_analysis", "PK Budget", row['PK_Budget'], "ton"),
            ("biaya_efisiensi", "achievement", "FFB Achievement", row['FFB_Process'] / max(row['FFB_Budget'], 1) * 100, "%"),
            ("biaya_efisiensi", "achievement", "CPO Achievement", row['CPO_Produce'] / max(row['CPO_Budget'], 1) * 100, "%"),
            ("biaya_efisiensi", "achievement", "PK Achievement", row['PK_Produce'] / max(row['PK_Budget'], 1) * 100, "%"),
        ]
        
        # Add domain-specific metrics
        for domain, category, name, value, unit in production_metrics + cost_metrics:
            # Determine status
            if "achievement" in category and value >= 90:
                status = "excellent"
            elif "achievement" in category and value >= 70:
                status = "good"
            elif "achievement" in category and value >= 50:
                status = "warning"
            else:
                status = "critical"
            
            domain_metric = BSPDomainMetrics(
                production_date=production_date,
                estate_id=estate.id,
                domain_type=domain,
                metric_category=category,
                metric_name=name,
                metric_value=value,
                unit=unit,
                benchmark_value=value * 1.1 if "efficiency" in category else None,
                target_value=value * 1.05 if "achievement" in category else None,
                status=status,
                domain_description=f"BSP {domain.replace('_', ' ').title()} Domain",
                metric_description_id=f"Metrik {name} untuk analisis {category.replace('_', ' ')}"
            )
            domain_metrics.append(domain_metric)
        
        return domain_metrics
    
    def populate_domain_knowledge(self):
        """Populate domain knowledge base for RAG system"""
        knowledge_base = [
            # Production Domain
            ("produksi", "tbs yield", "TBS yield analysis focuses on Fresh Fruit Bunches productivity per hectare", "TBS Yield = Total TBS Received / Plantation Area", 4),
            ("produksi", "cpo production", "Crude Palm Oil production from FFB processing", "CPO Yield = CPO Produced / FFB Processed", 4),
            ("produksi", "harvest forecast", "Predictive analysis of harvest volumes based on historical data", "Forecast = Historical Average × Seasonal Factor", 4),
            ("produksi", "block productivity", "Performance analysis by plantation block", "Productivity = TBS per Block / Block Area", 3),
            
            # Cost & Efficiency Domain
            ("biaya_efisiensi", "budget vs actual", "Comparison of planned vs actual production costs", "Variance = Actual - Budget", 4),
            ("biaya_efisiensi", "roi analysis", "Return on investment analysis for plantation operations", "ROI = (Revenue - Cost) / Cost × 100%", 4),
            ("biaya_efisiensi", "efficiency optimization", "Methods to improve operational efficiency", "Efficiency = Output / Input", 3),
            
            # Field HR Domain
            ("sdm_lapangan", "worker productivity", "Analysis of workforce productivity in harvesting operations", "Productivity = Output / Worker Hours", 3),
            ("sdm_lapangan", "attendance correlation", "Relationship between worker attendance and production", "Correlation = Attendance Rate vs Production Output", 2),
            
            # Land Mapping Domain
            ("peta_lahan", "spatial analysis", "Geographic analysis of plantation productivity", "Spatial Productivity = Yield by Geographic Location", 3),
            ("peta_lahan", "age distribution", "Analysis of palm tree age distribution across blocks", "Age Distribution = Tree Count by Age Group", 2),
            
            # Irrigation & Weather Domain
            ("irigasi_cuaca", "weather impact", "Analysis of weather patterns on production", "Weather Impact = Production Variation / Weather Index", 3),
            ("irigasi_cuaca", "irrigation optimization", "Water management for optimal production", "Irrigation Efficiency = Water Used / Yield", 3),
            
            # Reports Domain
            ("laporan", "automated insights", "AI-generated insights from plantation data", "Insights = Data Patterns + AI Analysis", 4),
            ("laporan", "predictive reporting", "Forward-looking analysis and projections", "Predictions = Historical Trends + ML Models", 4),
            
            # Home/Executive Domain
            ("beranda", "executive dashboard", "High-level KPIs and performance overview", "KPI = Key Performance Indicator", 5),
            ("beranda", "strategic insights", "Strategic recommendations based on operational data", "Strategy = Analysis + Recommendations", 4)
        ]
        
        for domain, keyword, context, response_template, expertise_level in knowledge_base:
            # Check if knowledge already exists
            existing = self.db.query(DomainKnowledge).filter(
                DomainKnowledge.domain_type == domain,
                DomainKnowledge.keyword == keyword
            ).first()
            
            if not existing:
                knowledge = DomainKnowledge(
                    domain_type=domain,
                    keyword=keyword,
                    context=context,
                    response_template=response_template,
                    domain_expertise_level=expertise_level,
                    keyword_id=f"{domain}_{keyword}".replace(" ", "_"),
                    context_id=context,
                    response_template_id=response_template
                )
                self.db.add(knowledge)
        
        self.db.commit()
        logger.info(f"Populated domain knowledge base with {len(knowledge_base)} entries")
    
    def ingest_data(self, csv_path: str) -> Dict[str, int]:
        """Main data ingestion pipeline"""
        try:
            logger.info("Starting palm plantation data ingestion...")
            
            # Create estate
            estate = self.create_estate()
            
            # Load CSV data
            df = self.load_csv_data(csv_path)
            
            # Clear existing data for fresh start
            self.db.query(PlantationProduction).filter(PlantationProduction.estate_id == estate.id).delete()
            self.db.query(BSPDomainMetrics).filter(BSPDomainMetrics.estate_id == estate.id).delete()
            self.db.commit()
            
            # Process records
            production_count = 0
            domain_metrics_count = 0
            
            for _, row in df.iterrows():
                # Create production record
                production = self.create_production_record(row, estate)
                self.db.add(production)
                production_count += 1
                
                # Create domain metrics
                domain_metrics = self.create_domain_metrics(row, estate)
                for metric in domain_metrics:
                    self.db.add(metric)
                    domain_metrics_count += 1
                
                # Batch commit for performance
                if production_count % 100 == 0:
                    self.db.commit()
                    logger.info(f"Processed {production_count} records...")
            
            # Final commit
            self.db.commit()
            
            # Populate domain knowledge base
            self.populate_domain_knowledge()
            
            logger.info(f"Data ingestion completed: {production_count} production records, {domain_metrics_count} domain metrics")
            
            return {
                "production_records": production_count,
                "domain_metrics": domain_metrics_count,
                "estate_id": estate.id
            }
            
        except Exception as e:
            self.db.rollback()
            logger.error(f"Data ingestion failed: {str(e)}")
            raise

def ingest_palm_plantation_data(db: Session, csv_path: str) -> Dict[str, int]:
    """Helper function to ingest palm plantation data"""
    ingestion = PalmPlantationDataIngestion(db)
    return ingestion.ingest_data(csv_path)