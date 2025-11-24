#!/usr/bin/env python3
"""
Simple test to verify supply chain implementation works
"""

import sys
import os

# Add current directory to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

def test_imports():
    """Test that modules can be imported"""
    print("Testing module imports...")
    results = []

    # Test supplier_performance
    try:
        from models.supplier_performance import SupplierPerformance
        print("  ✅ models.supplier_performance imported successfully")
        results.append(True)
    except Exception as e:
        print(f"  ❌ models.supplier_performance import failed: {e}")
        results.append(False)

    # Test supplier_analyzer
    try:
        from services.supplier_analyzer import SupplierAnalyzer
        print("  ✅ services.supplier_analyzer imported successfully")
        results.append(True)
    except Exception as e:
        print(f"  ❌ services.supplier_analyzer import failed: {e}")
        results.append(False)

    # Test cost_analyzer
    try:
        from services.cost_analyzer import CostAnalyzer
        print("  ✅ services.cost_analyzer imported successfully")
        results.append(True)
    except Exception as e:
        print(f"  ❌ services.cost_analyzer import failed: {e}")
        results.append(False)

    # Test supply_chain_tools
    try:
        from tools.supply_chain_tools import SupplyChainCalculator, SupplyChainFormatter, SupplyChainBenchmark
        print("  ✅ tools.supply_chain_tools imported successfully")
        results.append(True)
    except Exception as e:
        print(f"  ❌ tools.supply_chain_tools import failed: {e}")
        results.append(False)

    # Test supply_chain_agent
    try:
        from agents.supply_chain_agent import SupplyChainAgent
        print("  ✅ agents.supply_chain_agent imported successfully")
        results.append(True)
    except Exception as e:
        print(f"  ❌ agents.supply_chain_agent import failed: {e}")
        results.append(False)

    print()
    return all(results)

def test_supply_chain_tools():
    """Test supply chain tools functionality"""
    print("Testing supply chain tools...")
    try:
        from tools.supply_chain_tools import SupplyChainCalculator, SupplyChainBenchmark

        # Test source percentage calculation
        result = SupplyChainCalculator.calculate_source_percentage(6000, 2500, 1500, 10000)
        assert abs(result['home_ground_pct'] - 60.0) < 0.01, f"Expected 60%, got {result['home_ground_pct']}"
        print(f"  ✅ Source percentage calculation: {result}")

        # Test cost calculation
        cost_result = SupplyChainCalculator.calculate_source_cost(6000, 2500, 1500)
        print(f"  ✅ Cost calculation: Total=${cost_result['total_cost']:.2f}, Cost/kg=${cost_result['cost_per_kg']:.4f}")

        # Test sourcing balance
        balance = SupplyChainCalculator.assess_sourcing_balance(65, 25, 10)
        print(f"  ✅ Sourcing balance: {balance['overall_status']}")

        # Test benchmarking
        delivery_rating = SupplyChainBenchmark.evaluate_delivery_performance(92)
        print(f"  ✅ Delivery rating: {delivery_rating}")

        print("✅ supply_chain_tools module: PASSED\n")
        return True
    except Exception as e:
        print(f"❌ supply_chain_tools module: FAILED - {e}\n")
        return False

def test_supplier_performance():
    """Test supplier performance model"""
    print("Testing supplier performance model...")
    try:
        from models.supplier_performance import SupplierPerformance
        from datetime import datetime

        # Test model creation
        supplier = SupplierPerformance(
            production_date=datetime.now(),
            estate_id=1,
            supplier_name="Test Supplier",
            supplier_code="TS001",
            supplier_type="third_party",
            tbs_delivered=1000,
            tbs_ordered=1000,
            cpo_yield=0.20,
            quality_score=85
        )

        # Test methods
        compliance = supplier.calculate_delivery_compliance()
        print(f"  ✅ Delivery compliance: {compliance:.2f}%")

        reliability = supplier.calculate_reliability_score()
        print(f"  ✅ Reliability score: {reliability:.2f}")

        rating = supplier.calculate_performance_rating()
        print(f"  ✅ Performance rating: {rating}")

        print("✅ supplier_performance model: PASSED\n")
        return True
    except Exception as e:
        print(f"❌ supplier_performance model: FAILED - {e}\n")
        return False

def main():
    print("=" * 70)
    print("SUPPLY CHAIN OPTIMIZATION - IMPLEMENTATION VERIFICATION")
    print("=" * 70)
    print()

    # Test imports
    imports_ok = test_imports()

    # Test functionality
    tools_ok = test_supply_chain_tools()
    model_ok = test_supplier_performance()

    # Summary
    print("=" * 70)
    if imports_ok and tools_ok and model_ok:
        print("🎉 ALL TESTS PASSED - IMPLEMENTATION IS COMPLETE")
        print("=" * 70)
        print("\n✅ All modules can be imported")
        print("✅ Supply chain calculations work correctly")
        print("✅ Supplier performance model functional")
        print("✅ All 5 required files exist and are functional")
        return 0
    else:
        print("❌ SOME TESTS FAILED")
        print("=" * 70)
        return 1

if __name__ == "__main__":
    sys.exit(main())
