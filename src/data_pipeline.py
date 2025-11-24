"""
Palm Plantation Data Pipeline & ETL
Task 1: Data Pipeline & ETL for BSP QueryBot AI

This module handles the complete ETL pipeline for palm plantation data,
including CSV ingestion, data validation, and quality monitoring.
"""

import pandas as pd
from datetime import datetime, timezone
import logging
import os
from pathlib import Path
import hashlib
from sqlalchemy.orm import Session
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.sql import func
from typing import Dict, List, Tuple, Optional
import re

try:
    # Relative import for package usage
    from .database import SessionLocal
    from .config import settings
except ImportError:
    # Absolute import for standalone execution
    from database import SessionLocal
    from config import settings

# Models are imported from models.py (not the models/ package)
try:
    from .models import PlantationEstate, PlantationProduction, BSPDomainMetrics
except ImportError:
    from models import PlantationEstate, PlantationProduction, BSPDomainMetrics

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class PalmDataPipeline:
    """Main ETL pipeline for palm plantation data processing."""
    
    def __init__(self, data_source_path: str = None):
        # Default path assumes script is run from query-bot-ai directory
        if data_source_path is None:
            # Check if running from src directory
            if os.path.exists("Dataset-deskription/final_df.csv"):
                self.data_source_path = "Dataset-deskription/final_df.csv"
            # Check if running from project root
            elif os.path.exists("../Dataset-deskription/final_df.csv"):
                self.data_source_path = "../Dataset-deskription/final_df.csv"
            # Check with absolute path
            elif os.path.exists("/home/racx/the-project/Dataset-deskription/final_df.csv"):
                self.data_source_path = "/home/racx/the-project/Dataset-deskription/final_df.csv"
            else:
                self.data_source_path = "Dataset-deskription/final_df.csv"
        else:
            self.data_source_path = data_source_path

        self.session = None
        self.processed_records = 0
        self.validation_errors = []
        
    def __enter__(self):
        """Context manager entry."""
        self.session = SessionLocal()
        return self
        
    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit."""
        if self.session:
            self.session.close()
    
    def validate_csv_structure(self, df: pd.DataFrame) -> Tuple[bool, List[str]]:
        """Validate the CSV structure and required columns."""
        required_columns = [
            'RSDDT', 'BUKRS', 'BUKRS_DESC', 'TBSReceive', 'TBSHomeGround', 
            'TBSThirdParty', 'FFB_Process', 'CPO_Produce', 'PK_Produce', 
            'FFB_Budget', 'CPO_Budget', 'PK_Budget'
        ]
        
        errors = []
        missing_columns = set(required_columns) - set(df.columns.tolist())
        
        if missing_columns:
            errors.append(f"Missing required columns: {missing_columns}")
            
        # Check for empty dataframe
        if df.empty:
            errors.append("CSV file is empty")
            
        # Validate data types
        try:
            # Date validation
            pd.to_datetime(df['RSDDT'], format='%d/%m/%Y')
        except (ValueError, KeyError) as e:
            errors.append(f"Invalid date format in RSDDT column: {e}")
            
        # Numeric column validation
        numeric_columns = ['TBSReceive', 'TBSHomeGround', 'TBSThirdParty', 'FFB_Process', 
                          'CPO_Produce', 'PK_Produce', 'FFB_Budget', 'CPO_Budget', 'PK_Budget']
        
        for col in numeric_columns:
            if col in df.columns:
                try:
                    pd.to_numeric(df[col], errors='raise')
                except (ValueError, TypeError) as e:
                    errors.append(f"Invalid numeric data in column {col}: {e}")
        
        return len(errors) == 0, errors
    
    def clean_and_transform_data(self, df: pd.DataFrame) -> pd.DataFrame:
        """Clean and transform the raw CSV data."""
        logger.info("Starting data cleaning and transformation...")
        
        # Create a copy to avoid modifying original
        df_clean = df.copy()
        
        # Convert date format
        df_clean['RSDDT'] = pd.to_datetime(df_clean['RSDDT'], format='%d/%m/%Y', utc=True)
        
        # Convert numeric columns
        numeric_columns = ['TBSReceive', 'TBSHomeGround', 'TBSThirdParty', 'FFB_Process', 
                          'CPO_Produce', 'PK_Produce', 'FFB_Budget', 'CPO_Budget', 'PK_Budget']
        
        for col in numeric_columns:
            df_clean[col] = pd.to_numeric(df_clean[col], errors='coerce').fillna(0.0)
        
        # Calculate derived metrics
        df_clean['TBSReceive'] = df_clean['TBSReceive'].astype(float)
        df_clean['TBSHomeGround'] = df_clean['TBSHomeGround'].astype(float)
        df_clean['TBSThirdParty'] = df_clean['TBSThirdParty'].astype(float)
        df_clean['FFB_Process'] = df_clean['FFB_Process'].astype(float)
        df_clean['CPO_Produce'] = df_clean['CPO_Produce'].astype(float)
        df_clean['PK_Produce'] = df_clean['PK_Produce'].astype(float)
        
        # Calculate efficiency metrics
        df_clean['tbs_efficiency'] = df_clean.apply(
            lambda row: row['FFB_Process'] / row['TBSReceive'] if row['TBSReceive'] > 0 else 0.0, axis=1
        )
        
        df_clean['cpo_yield'] = df_clean.apply(
            lambda row: row['CPO_Produce'] / row['FFB_Process'] if row['FFB_Process'] > 0 else 0.0, axis=1
        )
        
        df_clean['pk_yield'] = df_clean.apply(
            lambda row: row['PK_Produce'] / row['FFB_Process'] if row['FFB_Process'] > 0 else 0.0, axis=1
        )
        
        # Calculate budget achievement
        df_clean['budget_achievement_ffb'] = df_clean.apply(
            lambda row: row['FFB_Process'] / row['FFB_Budget'] if row['FFB_Budget'] > 0 else 0.0, axis=1
        )
        
        df_clean['budget_achievement_cpo'] = df_clean.apply(
            lambda row: row['CPO_Produce'] / row['CPO_Budget'] if row['CPO_Budget'] > 0 else 0.0, axis=1
        )
        
        df_clean['budget_achievement_pk'] = df_clean.apply(
            lambda row: row['PK_Produce'] / row['PK_Budget'] if row['PK_Budget'] > 0 else 0.0, axis=1
        )
        
        # Remove records with invalid dates or missing essential data
        df_clean = df_clean.dropna(subset=['RSDDT'])
        
        logger.info(f"Data cleaning completed. Records: {len(df_clean)}")
        return df_clean
    
    def ensure_estate_exists(self, estate_code: str, estate_name: str) -> int:
        """Ensure plantation estate exists in database, return estate ID."""
        estate = self.session.query(PlantationEstate).filter(
            PlantationEstate.estate_code == estate_code
        ).first()
        
        if estate:
            return estate.id
            
        # Create new estate
        estate = PlantationEstate(
            estate_code=estate_code,
            estate_name=estate_name
        )
        self.session.add(estate)
        self.session.commit()
        self.session.refresh(estate)
        
        logger.info(f"Created new estate: {estate_code} - {estate_name}")
        return estate.id
    
    def insert_production_data(self, df: pd.DataFrame) -> Dict[str, int]:
        """Insert production data into database."""
        logger.info("Starting production data insertion...")
        
        inserted_count = 0
        updated_count = 0
        error_count = 0
        
        for _, row in df.iterrows():
            try:
                # Ensure estate exists
                estate_id = self.ensure_estate_exists(
                    row['BUKRS'], 
                    row['BUKRS_DESC']
                )
                
                # Check if record exists
                existing = self.session.query(PlantationProduction).filter(
                    PlantationProduction.production_date == row['RSDDT'],
                    PlantationProduction.estate_id == estate_id
                ).first()
                
                production_record = PlantationProduction(
                    production_date=row['RSDDT'],
                    estate_id=estate_id,
                    estate=row['BUKRS'],
                    
                    # TBS Sources
                    tbs_receive=row['TBSReceive'],
                    tbs_home_ground=row['TBSHomeGround'],
                    tbs_third_party=row['TBSThirdParty'],
                    
                    # Processing Output
                    ffb_process=row['FFB_Process'],
                    cpo_produce=row['CPO_Produce'],
                    pk_produce=row['PK_Produce'],
                    
                    # Budgets
                    ffb_budget=row['FFB_Budget'],
                    cpo_budget=row['CPO_Budget'],
                    pk_budget=row['PK_Budget'],
                    
                    # Calculated Metrics
                    tbs_efficiency=row['tbs_efficiency'],
                    cpo_yield=row['cpo_yield'],
                    pk_yield=row['pk_yield'],
                    budget_achievement_ffb=row['budget_achievement_ffb'],
                    budget_achievement_cpo=row['budget_achievement_cpo'],
                    budget_achievement_pk=row['budget_achievement_pk']
                )
                
                if existing:
                    # Update existing record
                    for attr, value in production_record.__dict__.items():
                        if not attr.startswith('_'):
                            setattr(existing, attr, value)
                    updated_count += 1
                else:
                    # Insert new record
                    self.session.add(production_record)
                    inserted_count += 1
                
                # Insert BSP domain metrics
                self._insert_domain_metrics(row, estate_id)
                
                self.processed_records += 1
                
                if self.processed_records % 50 == 0:
                    self.session.commit()
                    logger.info(f"Processed {self.processed_records} records...")
                    
            except Exception as e:
                error_count += 1
                logger.error(f"Error processing record {row['RSDDT']}: {e}")
                self.validation_errors.append(f"Record {row['RSDDT']}: {e}")
        
        # Final commit
        self.session.commit()
        
        logger.info(f"Data insertion completed:")
        logger.info(f"  Inserted: {inserted_count}")
        logger.info(f"  Updated: {updated_count}")
        logger.info(f"  Errors: {error_count}")
        
        return {
            'inserted': inserted_count,
            'updated': updated_count,
            'errors': error_count,
            'processed': self.processed_records
        }
    
    def _insert_domain_metrics(self, row: pd.Series, estate_id: int):
        """Insert domain-specific metrics for BSP analytics."""
        # Produksi Domain Metrics
        domain_metrics = [
            {
                'domain_type': 'produksi',
                'metric_category': 'TBS_Sources',
                'metric_name': 'TBS Receive',
                'metric_value': row['TBSReceive'],
                'unit': 'kg',
                'status': 'normal'
            },
            {
                'domain_type': 'produksi',
                'metric_category': 'TBS_Sources',
                'metric_name': 'TBS Home Ground',
                'metric_value': row['TBSHomeGround'],
                'unit': 'kg',
                'status': 'normal'
            },
            {
                'domain_type': 'produksi',
                'metric_category': 'TBS_Sources',
                'metric_name': 'TBS Third Party',
                'metric_value': row['TBSThirdParty'],
                'unit': 'kg',
                'status': 'normal'
            },
            {
                'domain_type': 'produksi',
                'metric_category': 'Processing_Output',
                'metric_name': 'FFB Process',
                'metric_value': row['FFB_Process'],
                'unit': 'kg',
                'status': 'normal'
            },
            {
                'domain_type': 'produksi',
                'metric_category': 'Processing_Output',
                'metric_name': 'CPO Produce',
                'metric_value': row['CPO_Produce'],
                'unit': 'kg',
                'status': 'normal'
            },
            {
                'domain_type': 'produksi',
                'metric_category': 'Processing_Output',
                'metric_name': 'PK Produce',
                'metric_value': row['PK_Produce'],
                'unit': 'kg',
                'status': 'normal'
            },
            {
                'domain_type': 'biaya_efisiensi',
                'metric_category': 'Budget_Achievement',
                'metric_name': 'FFB Budget Achievement',
                'metric_value': row['budget_achievement_ffb'],
                'unit': 'ratio',
                'status': 'warning' if row['budget_achievement_ffb'] < 0.9 else 'normal'
            },
            {
                'domain_type': 'biaya_efisiensi',
                'metric_category': 'Budget_Achievement',
                'metric_name': 'CPO Budget Achievement',
                'metric_value': row['budget_achievement_cpo'],
                'unit': 'ratio',
                'status': 'warning' if row['budget_achievement_cpo'] < 0.9 else 'normal'
            }
        ]
        
        for metric_data in domain_metrics:
            metric = BSPDomainMetrics(
                production_date=row['RSDDT'],
                estate_id=estate_id,
                **metric_data
            )
            self.session.add(metric)
    
    def run_etl_pipeline(self) -> Dict:
        """Execute complete ETL pipeline."""
        logger.info("="*50)
        logger.info("Starting Palm Plantation ETL Pipeline")
        logger.info("="*50)
        
        try:
            # Load CSV data
            logger.info(f"Loading data from: {self.data_source_path}")
            
            if not Path(self.data_source_path).exists():
                raise FileNotFoundError(f"Data file not found: {self.data_source_path}")
            
            df = pd.read_csv(self.data_source_path, sep=';')
            logger.info(f"Loaded {len(df)} records from CSV")
            
            # Validate structure
            is_valid, validation_errors = self.validate_csv_structure(df)
            if not is_valid:
                logger.error("CSV validation failed:")
                for error in validation_errors:
                    logger.error(f"  - {error}")
                raise ValueError("CSV validation failed")
            
            logger.info("CSV structure validation passed")
            
            # Clean and transform
            df_clean = self.clean_and_transform_data(df)
            
            # Insert to database
            result = self.insert_production_data(df_clean)
            
            # Generate quality report
            quality_report = self.generate_quality_report()
            
            logger.info("="*50)
            logger.info("ETL Pipeline Completed Successfully")
            logger.info("="*50)
            
            return {
                'success': True,
                'result': result,
                'quality_report': quality_report,
                'validation_errors': self.validation_errors
            }
            
        except Exception as e:
            logger.error(f"ETL Pipeline failed: {e}")
            return {
                'success': False,
                'error': str(e),
                'validation_errors': self.validation_errors
            }
    
    def generate_quality_report(self) -> Dict:
        """Generate data quality report."""
        try:
            total_records = self.session.query(PlantationProduction).count()
            
            # Get date range
            date_range = self.session.query(
                func.min(PlantationProduction.production_date),
                func.max(PlantationProduction.production_date)
            ).first()
            
            # Get estate count
            estate_count = self.session.query(PlantationEstate).count()
            
            # Get metrics summary
            metrics_summary = self.session.query(
                func.avg(PlantationProduction.tbs_efficiency),
                func.avg(PlantationProduction.cpo_yield),
                func.avg(PlantationProduction.budget_achievement_ffb)
            ).first()
            
            return {
                'total_records': total_records,
                'date_range': {
                    'start': date_range[0].isoformat() if date_range[0] else None,
                    'end': date_range[1].isoformat() if date_range[1] else None
                },
                'estate_count': estate_count,
                'metrics_averages': {
                    'tbs_efficiency': round(metrics_summary[0] or 0, 4),
                    'cpo_yield': round(metrics_summary[1] or 0, 4),
                    'budget_achievement_ffb': round(metrics_summary[2] or 0, 4)
                }
            }
        except Exception as e:
            logger.error(f"Error generating quality report: {e}")
            return {'error': str(e)}

def run_palm_data_pipeline():
    """Standalone function to run the data pipeline."""
    with PalmDataPipeline() as pipeline:
        result = pipeline.run_etl_pipeline()
        return result

if __name__ == "__main__":
    # Run pipeline when executed directly
    result = run_palm_data_pipeline()
    print(f"Pipeline result: {result}")