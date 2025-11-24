"""
Main ETL Pipeline for Palm Plantation Data
Integration Task 01: Data Pipeline & ETL

Orchestrates the complete ETL process: Extract → Validate → Transform → Load → Quality Monitor
"""

import pandas as pd
import logging
from typing import Dict, Optional, Tuple
from datetime import datetime
from sqlalchemy.orm import Session

from ..database import SessionLocal
from ..models import PlantationEstate, PlantationProduction, BSPDomainMetrics
from .validators.data_validator import DataValidator
from .transformers.data import DataTransformer
from ...services.data_quality import get_data_quality_monitor

logger = logging.getLogger(__name__)

class PalmDataETLPipeline:
    """
    Main ETL Pipeline for Palm Plantation Data Integration
    
    Orchestrates the complete data pipeline from CSV extraction 
    to database loading with comprehensive validation and monitoring.
    """
    
    def __init__(self, session: Session = None):
        self.session = session or SessionLocal()
        self.validator = DataValidator()
        self.transformer = DataTransformer()
        self.quality_monitor = get_data_quality_monitor(self.session)
        
        # Statistics tracking
        self.pipeline_stats = {
            'total_records': 0,
            'valid_records': 0,
            'invalid_records': 0,
            'processed_records': 0,
            'inserted_records': 0,
            'updated_records': 0,
            'errors': []
        }
    
    def extract_data(self, csv_path: str) -> pd.DataFrame:
        """
        Extract data from CSV file.
        
        Args:
            csv_path: Path to the CSV file
            
        Returns:
            DataFrame with raw data
        """
        logger.info(f"Extracting data from: {csv_path}")
        
        try:
            # Read CSV with proper encoding and separator
            df = pd.read_csv(csv_path, sep=';', encoding='utf-8')
            
            self.pipeline_stats['total_records'] = len(df)
            logger.info(f"Successfully extracted {len(df)} records from CSV")
            
            return df
            
        except Exception as e:
            error_msg = f"Failed to extract data from {csv_path}: {str(e)}"
            logger.error(error_msg)
            self.pipeline_stats['errors'].append(error_msg)
            raise
    
    def validate_data(self, df: pd.DataFrame) -> Tuple[pd.DataFrame, Dict]:
        """
        Validate extracted data according to business rules.
        
        Args:
            df: Raw DataFrame
            
        Returns:
            Tuple of (validated_df, validation_report)
        """
        logger.info("Starting data validation...")
        
        try:
            # Run comprehensive validation
            validation_report = self.validator.run_comprehensive_validation(df)
            
            # Filter valid records
            if validation_report['overall_status'] in ['PASSED', 'PASSED_WITH_WARNINGS']:
                logger.info("Data validation passed")
                self.pipeline_stats['valid_records'] = len(df)
                return df, validation_report
            else:
                logger.warning("Data validation failed with warnings")
                # Still proceed but mark as invalid
                self.pipeline_stats['invalid_records'] = len(df)
                return df, validation_report
                
        except Exception as e:
            error_msg = f"Data validation failed: {str(e)}"
            logger.error(error_msg)
            self.pipeline_stats['errors'].append(error_msg)
            raise
    
    def transform_data(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Transform validated data according to business logic.
        
        Args:
            df: Validated DataFrame
            
        Returns:
            Transformed DataFrame
        """
        logger.info("Starting data transformation...")
        
        try:
            # Apply transformations
            transformed_df = self.transformer.transform_data(df)
            
            logger.info(f"Successfully transformed data. Final shape: {transformed_df.shape}")
            return transformed_df
            
        except Exception as e:
            error_msg = f"Data transformation failed: {str(e)}"
            logger.error(error_msg)
            self.pipeline_stats['errors'].append(error_msg)
            raise
    
    def load_data(self, df: pd.DataFrame) -> Dict:
        """
        Load transformed data into database.
        
        Args:
            df: Transformed DataFrame
            
        Returns:
            Load statistics
        """
        logger.info("Starting database load...")
        
        load_stats = {
            'processed': 0,
            'inserted': 0,
            'updated': 0,
            'errors': 0
        }
        
        try:
            # Ensure estate record exists
            estate = self._ensure_estate_record()
            
            # Process each record
            for idx, row in df.iterrows():
                try:
                    load_stats['processed'] += 1
                    
                    # Check if record exists
                    existing = self.session.query(PlantationProduction).filter(
                        PlantationProduction.production_date == row['RSDDT'],
                        PlantationProduction.estate_id == estate.id
                    ).first()
                    
                    if existing:
                        # Update existing record
                        self._update_production_record(existing, row)
                        load_stats['updated'] += 1
                    else:
                        # Insert new record
                        new_record = self._create_production_record(estate, row)
                        self.session.add(new_record)
                        load_stats['inserted'] += 1
                
                except Exception as e:
                    load_stats['errors'] += 1
                    logger.error(f"Failed to process record {idx}: {str(e)}")
                    self.pipeline_stats['errors'].append(f"Record {idx}: {str(e)}")
            
            # Commit all changes
            self.session.commit()
            
            logger.info(f"Database load completed. Processed: {load_stats['processed']}, "
                       f"Inserted: {load_stats['inserted']}, Updated: {load_stats['updated']}, "
                       f"Errors: {load_stats['errors']}")
            
            # Update global stats
            self.pipeline_stats.update({
                'processed_records': load_stats['processed'],
                'inserted_records': load_stats['inserted'],
                'updated_records': load_stats['updated']
            })
            
            return load_stats
            
        except Exception as e:
            self.session.rollback()
            error_msg = f"Database load failed: {str(e)}"
            logger.error(error_msg)
            self.pipeline_stats['errors'].append(error_msg)
            raise
    
    def _ensure_estate_record(self) -> PlantationEstate:
        """Ensure the estate record exists in database."""
        estate = self.session.query(PlantationEstate).filter(
            PlantationEstate.code == '1SBS'
        ).first()
        
        if not estate:
            estate = PlantationEstate(
                code='1SBS',
                name='PT Bakrie Sumatera Plantation',
                location='Sumatera'
            )
            self.session.add(estate)
            self.session.flush()
        
        return estate
    
    def _create_production_record(self, estate: PlantationEstate, row: pd.Series) -> PlantationProduction:
        """Create a new production record."""
        return PlantationProduction(
            estate_id=estate.id,
            production_date=row['RSDDT'],
            tbs_receive=row['TBSReceive'],
            tbs_home_ground=row['TBSHomeGround'],
            tbs_third_party=row['TBSThirdParty'],
            ffb_process=row['FFB_Process'],
            cpo_produce=row['CPO_Produce'],
            pk_produce=row['PK_Produce'],
            tbs_efficiency=row['tbs_processing_efficiency'],
            cpo_yield=row['cpo_yield_percentage'],
            pk_yield=row['pk_yield_percentage'],
            total_oil_yield=row['total_oil_yield_percentage'],
            waste_percentage=row['processing_waste_percentage'],
            oil_to_bunch_ratio=row['oil_to_bunch_ratio'],
            budget_achievement_ffb=row['ffb_budget_achievement'],
            budget_achievement_cpo=row['cpo_budget_achievement'],
            budget_achievement_pk=row['pk_budget_achievement'],
            budget_variance_ffb=row['ffb_budget_variance'],
            budget_variance_cpo=row['cpo_budget_variance'],
            budget_variance_pk=row['pk_budget_variance'],
            overall_budget_achievement=row['overall_budget_achievement'],
            overall_budget_variance=row['overall_budget_variance'],
            cpo_cost_per_kg=row['cpo_cost_per_kg'],
            pk_cost_per_kg=row['pk_cost_per_kg']
        )
    
    def _update_production_record(self, record: PlantationProduction, row: pd.Series):
        """Update an existing production record."""
        record.tbs_receive = row['TBSReceive']
        record.tbs_home_ground = row['TBSHomeGround']
        record.tbs_third_party = row['TBSThirdParty']
        record.ffb_process = row['FFB_Process']
        record.cpo_produce = row['CPO_Produce']
        record.pk_produce = row['PK_Produce']
        record.tbs_efficiency = row['tbs_processing_efficiency']
        record.cpo_yield = row['cpo_yield_percentage']
        record.pk_yield = row['pk_yield_percentage']
        record.total_oil_yield = row['total_oil_yield_percentage']
        record.waste_percentage = row['processing_waste_percentage']
        record.oil_to_bunch_ratio = row['oil_to_bunch_ratio']
        record.budget_achievement_ffb = row['ffb_budget_achievement']
        record.budget_achievement_cpo = row['cpo_budget_achievement']
        record.budget_achievement_pk = row['pk_budget_achievement']
        record.budget_variance_ffb = row['ffb_budget_variance']
        record.budget_variance_cpo = row['cpo_budget_variance']
        record.budget_variance_pk = row['pk_budget_variance']
        record.overall_budget_achievement = row['overall_budget_achievement']
        record.overall_budget_variance = row['overall_budget_variance']
        record.cpo_cost_per_kg = row['cpo_cost_per_kg']
        record.pk_cost_per_kg = row['pk_cost_per_kg']
    
    def run_complete_pipeline(self, csv_path: str) -> Dict:
        """
        Run the complete ETL pipeline.
        
        Args:
            csv_path: Path to source CSV file
            
        Returns:
            Complete pipeline results
        """
        logger.info("=" * 60)
        logger.info("STARTING PALM PLANTATION ETL PIPELINE")
        logger.info("=" * 60)
        
        start_time = datetime.now()
        result = {
            'success': False,
            'start_time': start_time.isoformat(),
            'end_time': None,
            'duration_seconds': 0,
            'pipeline_stats': self.pipeline_stats,
            'validation_report': None,
            'load_stats': None,
            'quality_report': None,
            'error': None
        }
        
        try:
            # Step 1: Extract
            logger.info("STEP 1: EXTRACT DATA")
            df_raw = self.extract_data(csv_path)
            
            # Step 2: Validate
            logger.info("STEP 2: VALIDATE DATA")
            df_validated, validation_report = self.validate_data(df_raw)
            result['validation_report'] = validation_report
            
            # Step 3: Transform
            logger.info("STEP 3: TRANSFORM DATA")
            df_transformed = self.transform_data(df_validated)
            
            # Step 4: Load
            logger.info("STEP 4: LOAD TO DATABASE")
            load_stats = self.load_data(df_transformed)
            result['load_stats'] = load_stats
            
            # Step 5: Quality Assessment
            logger.info("STEP 5: QUALITY ASSESSMENT")
            quality_assessment = self.quality_monitor.assess_overall_data_quality()
            result['quality_report'] = quality_assessment
            
            # Calculate final results
            end_time = datetime.now()
            duration = (end_time - start_time).total_seconds()
            
            result.update({
                'success': True,
                'end_time': end_time.isoformat(),
                'duration_seconds': round(duration, 2)
            })
            
            logger.info("=" * 60)
            logger.info("ETL PIPELINE COMPLETED SUCCESSFULLY")
            logger.info("=" * 60)
            logger.info(f"Duration: {duration:.1f} seconds")
            logger.info(f"Total Records: {self.pipeline_stats['total_records']}")
            logger.info(f"Processed: {self.pipeline_stats['processed_records']}")
            logger.info(f"Inserted: {self.pipeline_stats['inserted_records']}")
            logger.info(f"Updated: {self.pipeline_stats['updated_records']}")
            logger.info(f"Quality Score: {quality_assessment.get('overall_quality_score', 0):.1f}%")
            
            return result
            
        except Exception as e:
            end_time = datetime.now()
            duration = (end_time - start_time).total_seconds()
            
            result.update({
                'success': False,
                'end_time': end_time.isoformat(),
                'duration_seconds': round(duration, 2),
                'error': str(e)
            })
            
            logger.error("=" * 60)
            logger.error("ETL PIPELINE FAILED")
            logger.error("=" * 60)
            logger.error(f"Error: {str(e)}")
            logger.error(f"Duration: {duration:.1f} seconds")
            
            # Rollback any database changes
            self.session.rollback()
            
            return result
        
        finally:
            # Close session
            if self.session:
                self.session.close()
    
    def run_incremental_pipeline(self, csv_path: str, start_date: str = None) -> Dict:
        """
        Run ETL pipeline for incremental updates.
        
        Args:
            csv_path: Path to source CSV file
            start_date: Only process records from this date onwards (YYYY-MM-DD)
            
        Returns:
            Pipeline results for incremental update
        """
        # Filter data by start date if provided
        if start_date:
            logger.info(f"Filtering data from date: {start_date}")
            df = self.extract_data(csv_path)
            df['RSDDT'] = pd.to_datetime(df['RSDDT'], format='%d/%m/%Y')
            df_filtered = df[df['RSDDT'] >= pd.to_datetime(start_date)]
            
            if df_filtered.empty:
                logger.info("No new records to process")
                return {
                    'success': True,
                    'message': 'No new records to process',
                    'records_processed': 0
                }
            
            logger.info(f"Processing {len(df_filtered)} incremental records")
            return self.run_complete_pipeline_from_df(df_filtered, csv_path)
        else:
            # Full pipeline if no date filter
            return self.run_complete_pipeline(csv_path)
    
    def run_complete_pipeline_from_df(self, df: pd.DataFrame, source_path: str = None) -> Dict:
        """
        Run complete pipeline starting from an already loaded DataFrame.
        
        Args:
            df: Loaded DataFrame
            source_path: Original source path for logging
            
        Returns:
            Pipeline results
        """
        logger.info("Running ETL pipeline from provided DataFrame...")
        
        start_time = datetime.now()
        result = {
            'success': False,
            'start_time': start_time.isoformat(),
            'end_time': None,
            'duration_seconds': 0,
            'source_path': source_path,
            'records_processed': len(df),
            'pipeline_stats': self.pipeline_stats,
            'error': None
        }
        
        try:
            # Use same pipeline steps but skip extraction
            self.pipeline_stats['total_records'] = len(df)
            
            # Validate
            df_validated, validation_report = self.validate_data(df)
            result['validation_report'] = validation_report
            
            # Transform
            df_transformed = self.transform_data(df_validated)
            
            # Load
            load_stats = self.load_data(df_transformed)
            result['load_stats'] = load_stats
            
            # Quality assessment
            quality_assessment = self.quality_monitor.assess_overall_data_quality()
            result['quality_report'] = quality_assessment
            
            end_time = datetime.now()
            duration = (end_time - start_time).total_seconds()
            
            result.update({
                'success': True,
                'end_time': end_time.isoformat(),
                'duration_seconds': round(duration, 2)
            })
            
            logger.info(f"Incremental ETL completed in {duration:.1f} seconds")
            return result
            
        except Exception as e:
            end_time = datetime.now()
            duration = (end_time - start_time).total_seconds()
            
            result.update({
                'success': False,
                'end_time': end_time.isoformat(),
                'duration_seconds': round(duration, 2),
                'error': str(e)
            })
            
            self.session.rollback()
            return result
        
        finally:
            if self.session:
                self.session.close()

def run_palm_etl_pipeline(csv_path: str, start_date: str = None) -> Dict:
    """
    Standalone function to run the palm plantation ETL pipeline.
    
    Args:
        csv_path: Path to source CSV file
        start_date: Start date for incremental updates (optional)
        
    Returns:
        Complete pipeline results
    """
    pipeline = PalmDataETLPipeline()
    
    if start_date:
        return pipeline.run_incremental_pipeline(csv_path, start_date)
    else:
        return pipeline.run_complete_pipeline(csv_path)

if __name__ == "__main__":
    # Test the ETL pipeline
    import sys
    
    if len(sys.argv) > 1:
        csv_file = sys.argv[1]
    else:
        csv_file = "Dataset-deskription/final_df.csv"
    
    print(f"Running ETL pipeline for: {csv_file}")
    result = run_palm_etl_pipeline(csv_file)
    
    print(f"Pipeline Result: {result}")