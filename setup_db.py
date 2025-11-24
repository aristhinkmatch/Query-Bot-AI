#!/usr/bin/env python3
"""
Setup script to initialize the BSP QueryBot AI system
"""

import os
import sys

def main():
    try:
        print("="*60)
        print("BSP QueryBot AI - System Setup")
        print("="*60)

        print("\n1. Creating database tables...")
        from database import Base, engine
        Base.metadata.create_all(bind=engine)
        print("   ✓ Database tables created successfully")

        print("\n2. Running ETL pipeline...")
        from data_pipeline import run_palm_data_pipeline

        # Set the data source path
        data_path = '/home/racx/the-project/Dataset-deskription/final_df.csv'

        if os.path.exists(data_path):
            print(f"   Found data file: {data_path}")
            result = run_palm_data_pipeline()

            print("\n   === PIPELINE RESULT ===")
            print(f"   Success: {result.get('success')}")

            if result.get('success'):
                res = result.get('result', {})
                print(f"   Records Processed: {res.get('processed')}")
                print(f"   Inserted: {res.get('inserted')}")
                print(f"   Updated: {res.get('updated')}")
                print(f"   Errors: {res.get('errors')}")

                # Show quality report
                qr = result.get('quality_report', {})
                if qr and not qr.get('error'):
                    print("\n   === QUALITY REPORT ===")
                    print(f"   Total Records: {qr.get('total_records', 'N/A')}")
                    print(f"   Date Range: {qr.get('date_range', {}).get('start', 'N/A')} to {qr.get('date_range', {}).get('end', 'N/A')}")
                    print(f"   Estates: {qr.get('estate_count', 'N/A')}")
                    tbs_eff = qr.get('metrics_averages', {}).get('tbs_efficiency')
                    cpo_yield = qr.get('metrics_averages', {}).get('cpo_yield')
                    tbs_eff_str = f"{tbs_eff:.4f}" if tbs_eff is not None else 'N/A'
                    cpo_yield_str = f"{cpo_yield:.4f}" if cpo_yield is not None else 'N/A'
                    print(f"   Avg TBS Efficiency: {tbs_eff_str}")
                    print(f"   Avg CPO Yield: {cpo_yield_str}")
                else:
                    print("\n   === QUALITY REPORT ===")
                    print(f"   Error: {qr.get('error', 'Unknown error')}")

            else:
                print(f"   ✗ Error: {result.get('error')}")
                if result.get('validation_errors'):
                    print("   Validation errors:")
                    for err in result['validation_errors'][:5]:  # Show first 5 errors
                        print(f"     - {err}")
        else:
            print(f"   ✗ Data file not found at: {data_path}")
            return 1

        print("\n" + "="*60)
        print("✓ Setup completed successfully!")
        print("="*60)

        return 0

    except Exception as e:
        print(f"\n✗ Setup failed: {e}")
        import traceback
        traceback.print_exc()
        return 1

if __name__ == "__main__":
    sys.exit(main())
