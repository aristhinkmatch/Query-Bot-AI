"""
Data Validator for Palm Plantation ETL
Integration Task 01: Data Pipeline & ETL

Validates palm plantation data according to schema and business rules.
"""

import pandas as pd
import logging
from typing import Dict, List, Tuple, Optional
from datetime import datetime

logger = logging.getLogger(__name__)

class DataValidator:
    """
    Data validation for palm plantation ETL pipeline.
    
    Validates CSV schema, data types, business rules, and data quality.
    """
    
    def __init__(self):
        self.required_columns = [
            'RSDDT', 'BUKRS', 'BUKRS_DESC', 'TBSReceive', 'TBSHomeGround', 
            'TBSThirdParty', 'FFB_Process', 'CPO_Produce', 'PK_Produce', 
            'FFB_Budget', 'CPO_Budget', 'PK_Budget'
        ]
        
        self.numeric_columns = [
            'TBSReceive', 'TBSHomeGround', 'TBSThirdParty', 'FFB_Process', 
            'CPO_Produce', 'PK_Produce', 'FFB_Budget', 'CPO_Budget', 'PK_Budget'
        ]
        
        self.validation_rules = {
            'max_tbs_receive': 2000000,  # 2M kg max daily TBS
            'min_tbs_receive': 0,
            'max_cpo_yield': 0.25,  # 25% max CPO yield
            'min_cpo_yield': 0.15,  # 15% min CPO yield
            'max_pk_yield': 0.08,   # 8% max PK yield
            'min_pk_yield': 0.02,   # 2% min PK yield
            'budget_tolerance': 0.20  # 20% budget variance tolerance
        }
    
    def validate_schema(self, df: pd.DataFrame) -> Tuple[bool, List[str]]:
        """
        Validate CSV schema and structure.
        
        Args:
            df: DataFrame to validate
            
        Returns:
            Tuple of (is_valid, error_list)
        """
        errors = []
        
        # Check if DataFrame is empty
        if df.empty:
            errors.append("DataFrame is empty")
            return False, errors
        
        # Check required columns
        missing_columns = set(self.required_columns) - set(df.columns.tolist())
        if missing_columns:
            errors.append(f"Missing required columns: {missing_columns}")
        
        # Check column count
        if len(df.columns) != len(self.required_columns):
            errors.append(f"Column count mismatch. Expected {len(self.required_columns)}, got {len(df.columns)}")
        
        return len(errors) == 0, errors
    
    def validate_data_types(self, df: pd.DataFrame) -> Tuple[bool, List[str]]:
        """
        Validate data types and formats.
        
        Args:
            df: DataFrame to validate
            
        Returns:
            Tuple of (is_valid, error_list)
        """
        errors = []
        
        # Validate date column
        try:
            date_series = pd.to_datetime(df['RSDDT'], format='%d/%m/%Y')
            invalid_dates = df[date_series.isna()]
            if not invalid_dates.empty:
                errors.append(f"Found {len(invalid_dates)} records with invalid date format in RSDDT")
        except Exception as e:
            errors.append(f"Date validation failed: {e}")
        
        # Validate numeric columns
        for col in self.numeric_columns:
            if col in df.columns:
                try:
                    # Check for non-numeric values
                    numeric_series = pd.to_numeric(df[col], errors='coerce')
                    nan_count = numeric_series.isna().sum()
                    if nan_count > 0:
                        errors.append(f"Column {col} has {nan_count} non-numeric values")
                    
                    # Check for negative values in columns that should be positive
                    if col in ['TBSReceive', 'TBSHomeGround', 'TBSThirdParty', 'FFB_Process', 'CPO_Produce', 'PK_Produce']:
                        negative_count = (df[col] < 0).sum()
                        if negative_count > 0:
                            errors.append(f"Column {col} has {negative_count} negative values (should be >= 0)")
                            
                except Exception as e:
                    errors.append(f"Failed to validate numeric column {col}: {e}")
        
        # Validate string columns
        if 'BUKRS' in df.columns:
            empty_codes = df['BUKRS'].isna().sum() + (df['BUKRS'] == '').sum()
            if empty_codes > 0:
                errors.append(f"BUKRS column has {empty_codes} empty values")
        
        if 'BUKRS_DESC' in df.columns:
            empty_descriptions = df['BUKRS_DESC'].isna().sum() + (df['BUKRS_DESC'] == '').sum()
            if empty_descriptions > 0:
                errors.append(f"BUKRS_DESC column has {empty_descriptions} empty values")
        
        return len(errors) == 0, errors
    
    def validate_business_rules(self, df: pd.DataFrame) -> Tuple[bool, List[str]]:
        """
        Validate palm plantation business rules.
        
        Args:
            df: DataFrame to validate
            
        Returns:
            Tuple of (is_valid, error_list)
        """
        errors = []
        
        # Business Rule 1: TBSReceive = TBSHomeGround + TBSThirdParty (with tolerance)
        tolerance = 0.05  # 5% tolerance
        tbs_diff = abs(df['TBSReceive'] - (df['TBSHomeGround'] + df['TBSThirdParty']))
        tbs_violations = (tbs_diff > (df['TBSReceive'] * tolerance)).sum()
        
        if tbs_violations > 0:
            errors.append(f"TBS reconciliation rule violated in {tbs_violations} records (tolerance: {tolerance*100}%)")
        
        # Business Rule 2: CPO_Produce ≤ FFB_Process
        cpo_violations = (df['CPO_Produce'] > df['FFB_Process']).sum()
        if cpo_violations > 0:
            errors.append(f"CPO production exceeds FFB processing in {cpo_violations} records")
        
        # Business Rule 3: PK_Produce ≤ FFB_Process
        pk_violations = (df['PK_Produce'] > df['FFB_Process']).sum()
        if pk_violations > 0:
            errors.append(f"PK production exceeds FFB processing in {pk_violations} records")
        
        # Business Rule 4: Reasonable CPO yield range
        cpo_yield = df['CPO_Produce'] / df['FFB_Process'].replace(0, pd.NA)
        low_cpo_yield = (cpo_yield < self.validation_rules['min_cpo_yield']).sum()
        high_cpo_yield = (cpo_yield > self.validation_rules['max_cpo_yield']).sum()
        
        if low_cpo_yield > 0:
            errors.append(f"{low_cpo_yield} records have CPO yield below minimum ({self.validation_rules['min_cpo_yield']*100}%)")
        if high_cpo_yield > 0:
            errors.append(f"{high_cpo_yield} records have CPO yield above maximum ({self.validation_rules['max_cpo_yield']*100}%)")
        
        # Business Rule 5: Reasonable PK yield range
        pk_yield = df['PK_Produce'] / df['FFB_Process'].replace(0, pd.NA)
        low_pk_yield = (pk_yield < self.validation_rules['min_pk_yield']).sum()
        high_pk_yield = (pk_yield > self.validation_rules['max_pk_yield']).sum()
        
        if low_pk_yield > 0:
            errors.append(f"{low_pk_yield} records have PK yield below minimum ({self.validation_rules['min_pk_yield']*100}%)")
        if high_pk_yield > 0:
            errors.append(f"{high_pk_yield} records have PK yield above maximum ({self.validation_rules['max_pk_yield']*100}%)")
        
        # Business Rule 6: Reasonable TBS volume
        tbs_outliers_low = (df['TBSReceive'] < self.validation_rules['min_tbs_receive']).sum()
        tbs_outliers_high = (df['TBSReceive'] > self.validation_rules['max_tbs_receive']).sum()
        
        if tbs_outliers_low > 0:
            errors.append(f"{tbs_outliers_low} records have TBS below minimum threshold")
        if tbs_outliers_high > 0:
            errors.append(f"{tbs_outliers_high} records have TBS above maximum threshold")
        
        return len(errors) == 0, errors
    
    def validate_data_continuity(self, df: pd.DataFrame) -> Tuple[bool, List[str]]:
        """
        Validate data continuity and completeness.
        
        Args:
            df: DataFrame to validate
            
        Returns:
            Tuple of (is_valid, error_list)
        """
        errors = []
        
        # Convert dates and sort
        df['RSDDT'] = pd.to_datetime(df['RSDDT'], format='%d/%m/%Y')
        df_sorted = df.sort_values('RSDDT')
        
        # Check for duplicate dates
        duplicate_dates = df_sorted['RSDDT'].duplicated().sum()
        if duplicate_dates > 0:
            errors.append(f"Found {duplicate_dates} duplicate date records")
        
        # Check date range
        min_date = df['RSDDT'].min()
        max_date = df['RSDDT'].max()
        date_range_days = (max_date - min_date).days
        
        if date_range_days > 0:
            expected_records = date_range_days + 1
            actual_records = len(df)
            if actual_records < expected_records * 0.5:  # Allow 50% missing days
                errors.append(f"Data gap detected: Expected ~{expected_records} daily records, got {actual_records}")
        
        # Check for records with zero production (might be valid for weekends/holidays)
        zero_production = (df['TBSReceive'] == 0).sum()
        if zero_production > len(df) * 0.3:  # More than 30% zero production
            errors.append(f"High number of zero production records: {zero_production} ({zero_production/len(df)*100:.1f}%)")
        
        return len(errors) == 0, errors
    
    def validate_outliers(self, df: pd.DataFrame) -> Tuple[bool, List[str]]:
        """
        Detect statistical outliers in production data.
        
        Args:
            df: DataFrame to validate
            
        Returns:
            Tuple of (is_valid, error_list)
        """
        errors = []
        
        # Use IQR method for outlier detection
        def detect_outliers(series, column_name):
            Q1 = series.quantile(0.25)
            Q3 = series.quantile(0.75)
            IQR = Q3 - Q1
            lower_bound = Q1 - 1.5 * IQR
            upper_bound = Q3 + 1.5 * IQR
            
            outliers = series[(series < lower_bound) | (series > upper_bound)]
            return len(outliers), lower_bound, upper_bound
        
        # Check outliers for key production metrics
        metrics_to_check = ['TBSReceive', 'CPO_Produce', 'FFB_Process']
        
        for metric in metrics_to_check:
            if metric in df.columns:
                outlier_count, lower_bound, upper_bound = detect_outliers(df[metric], metric)
                if outlier_count > 0:
                    errors.append(f"{metric} has {outlier_count} statistical outliers (range: {lower_bound:.0f} - {upper_bound:.0f})")
        
        return len(errors) == 0, errors
    
    def run_comprehensive_validation(self, df: pd.DataFrame) -> Dict:
        """
        Run all validation checks and generate comprehensive report.
        
        Args:
            df: DataFrame to validate
            
        Returns:
            Validation report dictionary
        """
        logger.info("Starting comprehensive data validation...")
        
        report = {
            'timestamp': datetime.now().isoformat(),
            'total_records': len(df),
            'validations': {},
            'overall_status': 'PASSED',
            'errors': [],
            'warnings': [],
            'quality_score': 0.0
        }
        
        validation_checks = [
            ('Schema Validation', self.validate_schema),
            ('Data Type Validation', self.validate_data_types),
            ('Business Rules Validation', self.validate_business_rules),
            ('Data Continuity Validation', self.validate_data_continuity),
            ('Outlier Detection', self.validate_outliers)
        ]
        
        passed_checks = 0
        
        for check_name, check_function in validation_checks:
            try:
                logger.info(f"Running {check_name}...")
                is_valid, check_errors = check_function(df)
                
                report['validations'][check_name] = {
                    'status': 'PASSED' if is_valid else 'FAILED',
                    'errors': check_errors,
                    'error_count': len(check_errors)
                }
                
                if is_valid:
                    passed_checks += 1
                    logger.info(f"{check_name}: PASSED")
                else:
                    report['errors'].extend(check_errors)
                    logger.warning(f"{check_name}: FAILED - {len(check_errors)} errors")
                    
            except Exception as e:
                error_msg = f"{check_name} failed with exception: {str(e)}"
                report['validations'][check_name] = {
                    'status': 'ERROR',
                    'errors': [error_msg],
                    'error_count': 1
                }
                report['errors'].append(error_msg)
                logger.error(error_msg)
        
        # Calculate quality score
        total_checks = len(validation_checks)
        report['quality_score'] = (passed_checks / total_checks) * 100
        
        # Determine overall status
        if report['quality_score'] == 100:
            report['overall_status'] = 'PASSED'
        elif report['quality_score'] >= 80:
            report['overall_status'] = 'PASSED_WITH_WARNINGS'
        else:
            report['overall_status'] = 'FAILED'
        
        # Add summary
        report['summary'] = {
            'checks_passed': passed_checks,
            'checks_total': total_checks,
            'total_errors': len(report['errors']),
            'validation_rate': f"{report['quality_score']:.1f}%"
        }
        
        logger.info(f"Validation completed. Overall status: {report['overall_status']}")
        logger.info(f"Quality score: {report['quality_score']:.1f}%")
        
        return report

def validate_palm_plantation_data(df: pd.DataFrame) -> Dict:
    """
    Standalone function to validate palm plantation data.
    
    Args:
        df: DataFrame containing palm plantation data
        
    Returns:
        Validation report
    """
    validator = DataValidator()
    return validator.run_comprehensive_validation(df)

if __name__ == "__main__":
    # Test validation with sample data
    import sys
    import os
    
    # Add parent directory to path
    sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    
    # Test with sample data
    sample_data = pd.DataFrame({
        'RSDDT': ['02/01/2024', '03/01/2024', '04/01/2024'],
        'BUKRS': ['1SBS', '1SBS', '1SBS'],
        'BUKRS_DESC': ['PT BAKRIE SUMATERA PLANTATION'] * 3,
        'TBSReceive': [440400, 485340, 650340],
        'TBSHomeGround': [435130, 446470, 465240],
        'TBSThirdParty': [5270, 38870, 185100],
        'FFB_Process': [507590, 388960, 657510],
        'CPO_Produce': [110921, 82014, 133499],
        'PK_Produce': [20567, 8597, 26692],
        'FFB_Budget': [21617.55] * 3,
        'CPO_Budget': [4437.625] * 3,
        'PK_Budget': [1019.34] * 3
    })
    
    report = validate_palm_plantation_data(sample_data)
    print(f"Validation Report: {report}")