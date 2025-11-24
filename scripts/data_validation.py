#!/usr/bin/env python3
"""
Standalone Data Validation Script for Palm Plantation ETL
Integration Task 01: Data Pipeline & ETL

Independent script to validate palm plantation CSV data before running ETL.
This script provides detailed validation reports and data quality assessment.
"""

import sys
import os
import argparse
import logging
from datetime import datetime
from pathlib import Path
import pandas as pd
import json

# Add project root to Python path
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from src.etl.validators.data_validator import validate_palm_plantation_data
from src.etl.transformers.data import transform_palm_plantation_data

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('data_validation.log'),
        logging.StreamHandler(sys.stdout)
    ]
)
logger = logging.getLogger(__name__)

def setup_arguments():
    """Setup command line arguments."""
    parser = argparse.ArgumentParser(
        description='Validate Palm Plantation CSV Data',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python data_validation.py --csv-path Dataset-deskription/final_df.csv
  python data_validation.py --csv-path data.csv --detailed-report
  python data_validation.py --csv-path data.csv --export-json validation_report.json
  python data_validation.py --csv-path data.csv --export-summary summary.txt
        """
    )
    
    parser.add_argument(
        '--csv-path',
        type=str,
        required=True,
        help='Path to the CSV file to validate'
    )
    
    parser.add_argument(
        '--detailed-report',
        action='store_true',
        help='Generate detailed validation report with all checks'
    )
    
    parser.add_argument(
        '--export-json',
        type=str,
        help='Export validation results to JSON file'
    )
    
    parser.add_argument(
        '--export-summary',
        type=str,
        help='Export validation summary to text file'
    )
    
    parser.add_argument(
        '--preview-data',
        action='store_true',
        help='Show data preview and statistics'
    )
    
    parser.add_argument(
        '--test-transform',
        action='store_true',
        help='Test data transformation after validation'
    )
    
    parser.add_argument(
        '--verbose', '-v',
        action='store_true',
        help='Enable verbose logging'
    )
    
    parser.add_argument(
        '--fail-on-errors',
        action='store_true',
        help='Exit with non-zero status if validation fails'
    )
    
    return parser.parse_args()

def load_and_preview_data(csv_path: str) -> pd.DataFrame:
    """Load CSV data and show preview."""
    logger.info(f"Loading data from: {csv_path}")
    
    try:
        # Try different separators
        for sep in [';', ',', '\t']:
            try:
                df = pd.read_csv(csv_path, sep=sep, nrows=10)  # Just load first 10 rows for preview
                if len(df.columns) > 1:  # Successfully loaded with this separator
                    logger.info(f"Using separator '{sep}' for CSV parsing")
                    break
            except:
                continue
        
        # Load full dataset
        df = pd.read_csv(csv_path, sep=sep)
        
        logger.info(f"Data loaded successfully:")
        logger.info(f"  Records: {len(df):,}")
        logger.info(f"  Columns: {len(df.columns)}")
        logger.info(f"  Memory usage: {df.memory_usage(deep=True).sum() / 1024**2:.1f} MB")
        
        return df
        
    except Exception as e:
        logger.error(f"Failed to load data: {e}")
        raise

def show_data_preview(df: pd.DataFrame):
    """Show data preview and statistics."""
    print("\n" + "="*60)
    print("DATA PREVIEW")
    print("="*60)
    
    print(f"\nColumn Names:")
    for i, col in enumerate(df.columns, 1):
        print(f"  {i:2d}. {col}")
    
    print(f"\nFirst 3 Records:")
    print(df.head(3).to_string())
    
    print(f"\nData Types:")
    for col, dtype in df.dtypes.items():
        print(f"  {col}: {dtype}")
    
    print(f"\nBasic Statistics:")
    numeric_cols = df.select_dtypes(include=['number']).columns
    if len(numeric_cols) > 0:
        print(df[numeric_cols].describe().round(2).to_string())
    
    print(f"\nMissing Values:")
    missing = df.isnull().sum()
    for col, count in missing.items():
        if count > 0:
            print(f"  {col}: {count} ({count/len(df)*100:.1f}%)")
    
    if missing.sum() == 0:
        print("  No missing values found")
    
    print("="*60)

def test_data_transformation(df: pd.DataFrame) -> bool:
    """Test data transformation after validation."""
    logger.info("Testing data transformation...")
    
    try:
        transformed_df = transform_palm_plantation_data(df)
        
        logger.info(f"Transformation test successful:")
        logger.info(f"  Original columns: {len(df.columns)}")
        logger.info(f"  Transformed columns: {len(transformed_df.columns)}")
        logger.info(f"  New columns added: {len(transformed_df.columns) - len(df.columns)}")
        
        # Show sample transformed data
        new_columns = [col for col in transformed_df.columns if col not in df.columns]
        if new_columns:
            print(f"\nNew calculated columns:")
            for col in new_columns[:10]:  # Show first 10 new columns
                if col in transformed_df.columns:
                    sample_val = transformed_df[col].iloc[0]
                    print(f"  {col}: {sample_val:.4f}" if isinstance(sample_val, float) else f"  {col}: {sample_val}")
        
        return True
        
    except Exception as e:
        logger.error(f"Transformation test failed: {e}")
        return False

def generate_detailed_report(validation_result: dict) -> str:
    """Generate detailed validation report."""
    lines = []
    
    lines.append("=" * 80)
    lines.append("DETAILED PALM PLANTATION DATA VALIDATION REPORT")
    lines.append("=" * 80)
    lines.append(f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    lines.append(f"CSV File: {validation_result.get('source_file', 'Unknown')}")
    lines.append(f"Total Records: {validation_result.get('total_records', 0):,}")
    lines.append("")
    
    # Overall Status
    lines.append("OVERALL VALIDATION STATUS:")
    status = validation_result.get('overall_status', 'UNKNOWN')
    quality_score = validation_result.get('quality_score', 0)
    lines.append(f"  Status: {status}")
    lines.append(f"  Quality Score: {quality_score:.1f}%")
    lines.append(f"  Summary: {validation_result.get('summary', {})}")
    lines.append("")
    
    # Detailed Validation Results
    lines.append("DETAILED VALIDATION CHECKS:")
    lines.append("-" * 40)
    
    validations = validation_result.get('validations', {})
    for check_name, check_result in validations.items():
        status = check_result.get('status', 'UNKNOWN')
        errors = check_result.get('errors', [])
        
        lines.append(f"\n{check_name}:")
        lines.append(f"  Status: {status}")
        lines.append(f"  Errors: {len(errors)}")
        
        if errors and len(errors) <= 10:  # Show all errors if 10 or fewer
            for error in errors:
                lines.append(f"    • {error}")
        elif len(errors) > 10:  # Show first 5 errors if more than 10
            for error in errors[:5]:
                lines.append(f"    • {error}")
            lines.append(f"    ... and {len(errors) - 5} more errors")
    
    # Error Summary
    all_errors = validation_result.get('errors', [])
    if all_errors:
        lines.append(f"\nCOMPLETE ERROR LIST ({len(all_errors)} total):")
        lines.append("-" * 40)
        for i, error in enumerate(all_errors[:50], 1):  # Show first 50 errors
            lines.append(f"{i:2d}. {error}")
        
        if len(all_errors) > 50:
            lines.append(f"    ... and {len(all_errors) - 50} more errors")
    
    # Recommendations
    lines.append(f"\nVALIDATION RECOMMENDATIONS:")
    lines.append("-" * 40)
    
    if status == 'PASSED':
        lines.append("✓ Data validation passed successfully")
        lines.append("✓ ETL pipeline can proceed")
    elif status == 'PASSED_WITH_WARNINGS':
        lines.append("⚠ Data validation passed with warnings")
        lines.append("⚠ Review warnings before proceeding with ETL")
        lines.append("⚠ ETL pipeline should work but monitor closely")
    else:
        lines.append("✗ Data validation failed")
        lines.append("✗ Fix critical errors before running ETL")
        lines.append("✗ Data quality is insufficient for reliable processing")
    
    lines.append("")
    lines.append("=" * 80)
    
    return "\n".join(lines)

def export_results(validation_result: dict, export_json: str = None, export_summary: str = None):
    """Export validation results to files."""
    
    if export_json:
        try:
            with open(export_json, 'w') as f:
                json.dump(validation_result, f, indent=2, default=str)
            logger.info(f"Validation results exported to: {export_json}")
        except Exception as e:
            logger.error(f"Failed to export JSON: {e}")
    
    if export_summary:
        try:
            detailed_report = generate_detailed_report(validation_result)
            with open(export_summary, 'w') as f:
                f.write(detailed_report)
            logger.info(f"Validation summary exported to: {export_summary}")
        except Exception as e:
            logger.error(f"Failed to export summary: {e}")

def main():
    """Main execution function."""
    logger.info("=" * 60)
    logger.info("PALM PLANTATION DATA VALIDATION SCRIPT")
    logger.info("=" * 60)
    
    # Parse arguments
    args = setup_arguments()
    
    # Setup logging level
    if args.verbose:
        logging.getLogger().setLevel(logging.DEBUG)
    
    try:
        # Load and preview data if requested
        df = load_and_preview_data(args.csv_path)
        
        if args.preview_data:
            show_data_preview(df)
        
        # Add source file to validation result
        validation_result = validate_palm_plantation_data(df)
        validation_result['source_file'] = args.csv_path
        validation_result['validation_timestamp'] = datetime.now().isoformat()
        
        # Generate and display results
        print("\n" + "=" * 60)
        print("VALIDATION RESULTS")
        print("=" * 60)
        
        print(f"Status: {validation_result['overall_status']}")
        print(f"Quality Score: {validation_result['quality_score']:.1f}%")
        print(f"Total Records: {validation_result['total_records']:,}")
        print(f"Errors Found: {len(validation_result.get('errors', []))}")
        
        # Show summary
        summary = validation_result.get('summary', {})
        if summary:
            print(f"\nSummary:")
            for key, value in summary.items():
                print(f"  {key}: {value}")
        
        # Show key errors (first 5)
        errors = validation_result.get('errors', [])
        if errors:
            print(f"\nKey Validation Errors (showing first 5 of {len(errors)}):")
            for i, error in enumerate(errors[:5], 1):
                print(f"  {i}. {error}")
            if len(errors) > 5:
                print(f"  ... and {len(errors) - 5} more errors")
        
        # Generate detailed report if requested
        if args.detailed_report:
            print("\n" + "=" * 60)
            print("DETAILED VALIDATION REPORT")
            print("=" * 60)
            detailed_report = generate_detailed_report(validation_result)
            print(detailed_report)
        
        # Test transformation if requested
        if args.test_transform:
            print("\n" + "=" * 60)
            print("TRANSFORMATION TEST")
            print("=" * 60)
            transform_success = test_data_transformation(df)
            if transform_success:
                print("✓ Transformation test passed")
            else:
                print("✗ Transformation test failed")
        
        # Export results if requested
        export_results(validation_result, args.export_json, args.export_summary)
        
        # Determine exit status
        status_code = 0
        if validation_result['overall_status'] == 'FAILED':
            status_code = 1
            print("\n❌ VALIDATION FAILED - Critical errors found")
        elif validation_result['overall_status'] == 'PASSED_WITH_WARNINGS':
            print("\n⚠️ VALIDATION PASSED WITH WARNINGS")
        else:
            print("\n✅ VALIDATION PASSED")
        
        if args.fail_on_errors and validation_result['overall_status'] in ['FAILED', 'PASSED_WITH_WARNINGS']:
            status_code = 1
        
        sys.exit(status_code)
        
    except KeyboardInterrupt:
        logger.warning("Validation interrupted by user")
        sys.exit(130)
        
    except Exception as e:
        logger.error(f"Validation script failed: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()