#!/usr/bin/env python3
"""
ETL Pipeline Execution Script
Integration Task 01: Data Pipeline & ETL

Standalone script to run the complete palm plantation ETL pipeline
with validation, monitoring, and quality reporting.
"""

import sys
import os
import argparse
import logging
from datetime import datetime
from pathlib import Path

# Add project root to Python path
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from src.etl.palm_data_pipeline import run_palm_etl_pipeline
from src.services.data_quality_monitor import get_data_quality_monitor

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('etl_pipeline.log'),
        logging.StreamHandler(sys.stdout)
    ]
)
logger = logging.getLogger(__name__)

def setup_arguments():
    """Setup command line arguments."""
    parser = argparse.ArgumentParser(
        description='Run Palm Plantation ETL Pipeline',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python run_etl.py --csv-path Dataset-deskription/final_df.csv
  python run_etl.py --dry-run
  python run_etl.py --validate-only --csv-path custom_data.csv
  python run_etl.py --quality-report
        """
    )
    
    parser.add_argument(
        '--csv-path',
        type=str,
        default='Dataset-deskription/final_df.csv',
        help='Path to the CSV file containing palm plantation data'
    )
    
    parser.add_argument(
        '--dry-run',
        action='store_true',
        help='Perform validation only, do not load to database'
    )
    
    parser.add_argument(
        '--validate-only',
        action='store_true',
        help='Only validate data without running full ETL'
    )
    
    parser.add_argument(
        '--quality-report',
        action='store_true',
        help='Generate data quality report'
    )
    
    parser.add_argument(
        '--verbose', '-v',
        action='store_true',
        help='Enable verbose logging'
    )
    
    parser.add_argument(
        '--output-dir',
        type=str,
        default='./output',
        help='Directory for output files and reports'
    )
    
    return parser.parse_args()

def validate_csv_file(csv_path: str) -> bool:
    """Validate that CSV file exists and is accessible."""
    if not os.path.exists(csv_path):
        logger.error(f"CSV file not found: {csv_path}")
        return False
    
    if not os.path.isfile(csv_path):
        logger.error(f"Path is not a file: {csv_path}")
        return False
    
    try:
        with open(csv_path, 'r') as f:
            # Try to read first line
            first_line = f.readline()
            if not first_line:
                logger.error("CSV file is empty")
                return False
    except Exception as e:
        logger.error(f"Cannot read CSV file: {e}")
        return False
    
    logger.info(f"CSV file validation passed: {csv_path}")
    return True

def save_etl_report(result: dict, output_dir: str):
    """Save ETL execution report to file."""
    try:
        os.makedirs(output_dir, exist_ok=True)
        
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        report_file = os.path.join(output_dir, f'etl_report_{timestamp}.json')
        
        import json
        with open(report_file, 'w') as f:
            json.dump(result, f, indent=2, default=str)
        
        logger.info(f"ETL report saved to: {report_file}")
        
    except Exception as e:
        logger.error(f"Failed to save ETL report: {e}")

def generate_quality_report(output_dir: str):
    """Generate and save data quality report."""
    try:
        monitor = get_data_quality_monitor()
        
        logger.info("Generating data quality report...")
        quality_report = monitor.generate_quality_report()
        
        # Save quality report
        os.makedirs(output_dir, exist_ok=True)
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        quality_file = os.path.join(output_dir, f'data_quality_report_{timestamp}.txt')
        
        with open(quality_file, 'w') as f:
            f.write(quality_report)
        
        logger.info(f"Data quality report saved to: {quality_file}")
        
        # Also log the report
        logger.info("Data Quality Report:")
        logger.info("-" * 50)
        for line in quality_report.split('\n'):
            logger.info(line)
        logger.info("-" * 50)
        
        monitor.session.close()
        
    except Exception as e:
        logger.error(f"Failed to generate quality report: {e}")

def main():
    """Main execution function."""
    logger.info("=" * 60)
    logger.info("PALM PLANTATION ETL PIPELINE")
    logger.info("=" * 60)
    
    # Parse arguments
    args = setup_arguments()
    
    # Setup logging level
    if args.verbose:
        logging.getLogger().setLevel(logging.DEBUG)
        logger.debug("Verbose logging enabled")
    
    # Validate CSV file
    if not validate_csv_file(args.csv_path):
        sys.exit(1)
    
    # Create output directory
    os.makedirs(args.output_dir, exist_ok=True)
    
    try:
        if args.validate_only:
            logger.info("Running validation-only mode...")
            
            # Import and run validation
            from src.etl.validators.data_validator import validate_palm_plantation_data
            import pandas as pd
            
            # Load and validate data
            df = pd.read_csv(args.csv_path, sep=';')
            validation_result = validate_palm_plantation_data(df)
            
            logger.info("Validation completed:")
            logger.info(f"  Status: {validation_result['overall_status']}")
            logger.info(f"  Quality Score: {validation_result['quality_score']:.1f}%")
            logger.info(f"  Errors: {validation_result['total_errors']}")
            
            if validation_result['errors']:
                logger.warning("Validation Errors:")
                for error in validation_result['errors'][:10]:  # Show first 10 errors
                    logger.warning(f"  • {error}")
            
            # Save validation report
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            validation_file = os.path.join(args.output_dir, f'validation_report_{timestamp}.json')
            
            import json
            with open(validation_file, 'w') as f:
                json.dump(validation_result, f, indent=2, default=str)
            
            logger.info(f"Validation report saved to: {validation_file}")
            
            if validation_result['overall_status'] == 'FAILED':
                sys.exit(1)
                
        elif args.dry_run:
            logger.info("Running dry-run mode...")
            
            # Load data for validation
            import pandas as pd
            df = pd.read_csv(args.csv_path, sep=';')
            
            logger.info(f"CSV Data Summary:")
            logger.info(f"  Total records: {len(df)}")
            logger.info(f"  Columns: {list(df.columns)}")
            logger.info(f"  Date range: {df['RSDDT'].min()} to {df['RSDDT'].max()}")
            logger.info(f"  Estimated processing time: {len(df) * 0.1:.1f} seconds")
            
            # Check data quality
            from src.etl.validators.data_validator import validate_palm_plantation_data
            validation_result = validate_palm_plantation_data(df)
            
            logger.info(f"Dry-run validation:")
            logger.info(f"  Status: {validation_result['overall_status']}")
            logger.info(f"  Quality Score: {validation_result['quality_score']:.1f}%")
            
            if validation_result['overall_status'] == 'FAILED':
                logger.error("Dry-run validation failed. Aborting ETL execution.")
                sys.exit(1)
            
        else:
            # Run full ETL pipeline
            logger.info("Running full ETL pipeline...")
            logger.info(f"Source CSV: {args.csv_path}")
            
            start_time = datetime.now()
            result = run_palm_etl_pipeline(args.csv_path)
            end_time = datetime.now()
            
            execution_time = (end_time - start_time).total_seconds()
            
            logger.info("=" * 60)
            logger.info("ETL PIPELINE EXECUTION SUMMARY")
            logger.info("=" * 60)
            logger.info(f"Execution Time: {execution_time:.1f} seconds")
            logger.info(f"Status: {'SUCCESS' if result['success'] else 'FAILED'}")
            
            if result['success']:
                logger.info(f"Records Processed: {result['load_stats']['processed']}")
                logger.info(f"Records Inserted: {result['load_stats']['inserted']}")
                logger.info(f"Records Updated: {result['load_stats']['updated']}")
                logger.info(f"Errors: {result['load_stats']['errors']}")
                
                if result['quality_report']:
                    logger.info(f"Data Quality Score: {result['quality_report'].get('quality_score', 0):.1f}%")
                
                # Save detailed report
                save_etl_report(result, args.output_dir)
                
                # Generate quality report if requested
                if args.quality_report:
                    generate_quality_report(args.output_dir)
                
            else:
                logger.error(f"ETL Pipeline Failed: {result.get('error', 'Unknown error')}")
                if result.get('validation_errors'):
                    logger.error("Validation Errors:")
                    for error in result['validation_errors'][:10]:
                        logger.error(f"  • {error}")
                
                sys.exit(1)
        
        logger.info("=" * 60)
        logger.info("ETL PIPELINE COMPLETED SUCCESSFULLY")
        logger.info("=" * 60)
        
    except KeyboardInterrupt:
        logger.warning("ETL Pipeline interrupted by user")
        sys.exit(130)
        
    except Exception as e:
        logger.error(f"ETL Pipeline failed with exception: {e}")
        logger.exception("Exception details:")
        sys.exit(1)

if __name__ == "__main__":
    main()