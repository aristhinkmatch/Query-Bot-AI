import pandas as pd
from datetime import datetime
from typing import List, Dict, Optional
import logging

try:
    from ..database import SessionLocal
    from ..domain_models.tbs_production import TBSProduction
    from ..models import PlantationProduction, PlantationEstate
except ImportError:
    from database import SessionLocal
    from domain_models.tbs_production import TBSProduction
    from models import PlantationProduction, PlantationEstate

logger = logging.getLogger(__name__)

class ETLPipeline:
    """
    ETL Pipeline for processing palm plantation data from final_df.csv
    and loading it into the database.
    """
    def __init__(self, csv_path: str = "/home/racx/the-project/Dataset-deskription/final_df.csv"):
        self.csv_path = csv_path
        self.db = SessionLocal()

    def load_final_df_csv(self) -> pd.DataFrame:
        """
        Load and parse the final_df.csv file

        Expected columns:
        - RSDDT (date)
        - BUKRS (company code)
        - BUKRS_DESC (company description)
        - TBSReceive (total TBS received)
        - TBSHomeGround (TBS from own plantations)
        - TBSThirdParty (TBS from third-party suppliers)
        - FFB_Process (FFB processed)
        - CPO_Produce (CPO produced)
        - PK_Produce (PK produced)
        - FFB_Budget (FFB budget)
        - CPO_Budget (CPO budget)
        - PK_Budget (PK budget)
        """
        try:
            logger.info(f"Loading data from {self.csv_path}")

            # Read CSV with semicolon separator
            df = pd.read_csv(self.csv_path, sep=';')

            logger.info(f"Loaded {len(df)} rows from CSV")
            logger.info(f"Columns: {list(df.columns)}")

            # Validate required columns
            required_columns = ['RSDDT', 'BUKRS', 'BUKRS_DESC', 'TBSReceive', 'TBSHomeGround', 'TBSThirdParty']
            missing_columns = [col for col in required_columns if col not in df.columns]

            if missing_columns:
                raise ValueError(f"Missing required columns: {missing_columns}")

            return df
        except Exception as e:
            logger.error(f"Error loading CSV: {e}")
            raise

    def transform_data(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Transform the loaded data for database insertion
        """
        try:
            logger.info("Transforming data...")

            # Make a copy to avoid modifying original
            df_transformed = df.copy()

            # Convert date column
            df_transformed['RSDDT'] = pd.to_datetime(df_transformed['RSDDT'], format='%d/%m/%Y', errors='coerce')

            # Fill NaN values with 0 for numeric columns
            numeric_columns = ['TBSReceive', 'TBSHomeGround', 'TBSThirdParty', 'FFB_Process', 'CPO_Produce', 'PK_Produce']
            for col in numeric_columns:
                if col in df_transformed.columns:
                    df_transformed[col] = df_transformed[col].fillna(0)

            # Remove rows with invalid dates
            df_transformed = df_transformed.dropna(subset=['RSDDT'])

            # Sort by date
            df_transformed = df_transformed.sort_values('RSDDT')

            logger.info(f"Transformed data: {len(df_transformed)} valid rows")
            return df_transformed

        except Exception as e:
            logger.error(f"Error transforming data: {e}")
            raise

    def load_to_database(self, df: pd.DataFrame) -> int:
        """
        Load transformed data to the database

        Returns:
            Number of records inserted
        """
        try:
            logger.info("Loading data to database...")

            records_inserted = 0
            records_updated = 0

            for _, row in df.iterrows():
                # Check if record already exists
                existing = self.db.query(TBSProduction).filter(
                    TBSProduction.production_date == row['RSDDT'],
                    TBSProduction.company_code == row['BUKRS']
                ).first()

                # Create TBSProduction record
                tbs_record = TBSProduction(
                    production_date=row['RSDDT'],
                    company_code=row['BUKRS'],
                    company_name=row['BUKRS_DESC'],
                    tbs_receive=float(row['TBSReceive']),
                    tbs_home_ground=float(row['TBSHomeGround']),
                    tbs_third_party=float(row['TBSThirdParty']),
                    ffb_process=float(row.get('FFB_Process', 0)),
                    cpo_produce=float(row.get('CPO_Produce', 0)),
                    pk_produce=float(row.get('PK_Produce', 0)),
                    ffb_budget=float(row.get('FFB_Budget', 0)),
                    cpo_budget=float(row.get('CPO_Budget', 0)),
                    pk_budget=float(row.get('PK_Budget', 0))
                )

                # Calculate efficiency metrics
                tbs_record.calculate_efficiency_metrics()

                if existing:
                    # Update existing record
                    existing.tbs_receive = tbs_record.tbs_receive
                    existing.tbs_home_ground = tbs_record.tbs_home_ground
                    existing.tbs_third_party = tbs_record.tbs_third_party
                    existing.ffb_process = tbs_record.ffb_process
                    existing.cpo_produce = tbs_record.cpo_produce
                    existing.pk_produce = tbs_record.pk_produce
                    existing.ffb_budget = tbs_record.ffb_budget
                    existing.cpo_budget = tbs_record.cpo_budget
                    existing.pk_budget = tbs_record.pk_budget
                    existing.tbs_efficiency = tbs_record.tbs_efficiency
                    existing.cpo_yield = tbs_record.cpo_yield
                    existing.pk_yield = tbs_record.pk_yield
                    existing.updated_at = datetime.utcnow()
                    records_updated += 1
                else:
                    # Insert new record
                    self.db.add(tbs_record)
                    records_inserted += 1

            # Commit the transaction
            self.db.commit()

            logger.info(f"Database load complete: {records_inserted} inserted, {records_updated} updated")
            return records_inserted + records_updated

        except Exception as e:
            logger.error(f"Error loading to database: {e}")
            self.db.rollback()
            raise

    def load_to_plantation_production(self, df: pd.DataFrame) -> int:
        """
        Also load data to the existing PlantationProduction table for compatibility
        """
        try:
            logger.info("Loading data to PlantationProduction table...")

            # First, ensure estate exists
            estate = self.db.query(PlantationEstate).filter(
                PlantationEstate.estate_code == '1SBS'
            ).first()

            if not estate:
                estate = PlantationEstate(
                    estate_code='1SBS',
                    estate_name='PT Bakrie Sumatera Plantation'
                )
                self.db.add(estate)
                self.db.commit()

            records_inserted = 0
            records_updated = 0

            for _, row in df.iterrows():
                # Check if record already exists
                existing = self.db.query(PlantationProduction).filter(
                    PlantationProduction.production_date == row['RSDDT'],
                    PlantationProduction.estate_id == estate.id
                ).first()

                # Create PlantationProduction record
                prod_record = PlantationProduction(
                    production_date=row['RSDDT'],
                    estate_id=estate.id,
                    estate='1SBS',
                    tbs_receive=float(row['TBSReceive']),
                    tbs_home_ground=float(row['TBSHomeGround']),
                    tbs_third_party=float(row['TBSThirdParty']),
                    ffb_process=float(row.get('FFB_Process', 0)),
                    cpo_produce=float(row.get('CPO_Produce', 0)),
                    pk_produce=float(row.get('PK_Produce', 0)),
                    ffb_budget=float(row.get('FFB_Budget', 0)),
                    cpo_budget=float(row.get('CPO_Budget', 0)),
                    pk_budget=float(row.get('PK_Budget', 0))
                )

                # Calculate efficiency metrics
                prod_record.tbs_efficiency = (prod_record.ffb_process / prod_record.tbs_receive) if prod_record.tbs_receive > 0 else 0
                prod_record.cpo_yield = (prod_record.cpo_produce / prod_record.ffb_process) if prod_record.ffb_process > 0 else 0
                prod_record.pk_yield = (prod_record.pk_produce / prod_record.ffb_process) if prod_record.ffb_process > 0 else 0

                if existing:
                    # Update existing record
                    existing.tbs_receive = prod_record.tbs_receive
                    existing.tbs_home_ground = prod_record.tbs_home_ground
                    existing.tbs_third_party = prod_record.tbs_third_party
                    existing.ffb_process = prod_record.ffb_process
                    existing.cpo_produce = prod_record.cpo_produce
                    existing.pk_produce = prod_record.pk_produce
                    existing.ffb_budget = prod_record.ffb_budget
                    existing.cpo_budget = prod_record.cpo_budget
                    existing.pk_budget = prod_record.pk_budget
                    existing.tbs_efficiency = prod_record.tbs_efficiency
                    existing.cpo_yield = prod_record.cpo_yield
                    existing.pk_yield = prod_record.pk_yield
                    existing.updated_at = datetime.utcnow()
                    records_updated += 1
                else:
                    # Insert new record
                    self.db.add(prod_record)
                    records_inserted += 1

            # Commit the transaction
            self.db.commit()

            logger.info(f"PlantationProduction load complete: {records_inserted} inserted, {records_updated} updated")
            return records_inserted + records_updated

        except Exception as e:
            logger.error(f"Error loading to PlantationProduction: {e}")
            self.db.rollback()
            raise

    def run_full_pipeline(self) -> Dict[str, int]:
        """
        Run the complete ETL pipeline

        Returns:
            Dictionary with counts of records processed
        """
        try:
            logger.info("Starting full ETL pipeline...")

            # Load CSV
            df = self.load_final_df_csv()

            # Transform data
            df_transformed = self.transform_data(df)

            # Load to database
            tbs_records = self.load_to_database(df_transformed)
            prod_records = self.load_to_plantation_production(df_transformed)

            logger.info("ETL pipeline completed successfully")

            return {
                "tbs_records": tbs_records,
                "production_records": prod_records,
                "total_rows_processed": len(df_transformed)
            }

        except Exception as e:
            logger.error(f"ETL pipeline failed: {e}")
            raise
        finally:
            self.db.close()

    def close(self):
        """Close database connection"""
        self.db.close()
