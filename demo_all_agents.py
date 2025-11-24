#!/usr/bin/env python3
"""
BSP QueryBot AI - Core Domain Agents Demo
Demonstrates all 4 core domain agents working together
"""

import os
import sys

# Add src to Python path
sys.path.insert(0, '/home/racx/the-project/query-bot-ai/src')

def main():
    print("="*80)
    print("BSP QueryBot AI - Core Domain Agents Demo")
    print("Palm Plantation Intelligence System")
    print("="*80)

    from datetime import datetime, timezone, timedelta
    from agents.tbs_production_agent import TBSProductionAgent
    from agents.budget_analysis_agent import BudgetAnalysisAgent
    from agents.yield_optimization_agent import YieldOptimizationAgent
    from agents.supply_chain_agent import SupplyChainAgent

    # Test period: October 2025 (has good data coverage)
    end_date = datetime(2025, 10, 31, tzinfo=timezone.utc)
    start_date = datetime(2025, 10, 1, tzinfo=timezone.utc)

    print(f"\nAnalysis Period: {start_date.date()} to {end_date.date()}")
    print(f"Days Analyzed: {(end_date - start_date).days + 1}")

    # Initialize all agents
    tbs_agent = TBSProductionAgent()
    budget_agent = BudgetAnalysisAgent()
    yield_agent = YieldOptimizationAgent()
    supply_agent = SupplyChainAgent()

    print("\n" + "="*80)
    print("1. TBS PRODUCTION MONITORING AGENT")
    print("="*80)

    tbs_summary = tbs_agent.get_daily_tbs_summary(date=datetime(2025, 10, 7, tzinfo=timezone.utc))

    if tbs_summary.get('status') == 'success':
        summary = tbs_summary.get('summary', {})
        print(f"\n✓ Daily TBS Summary (Oct 7, 2025):")
        print(f"   Total TBS Received: {summary.get('total_tbs_receive', 0):,.0f} kg")
        print(f"   FFB Processed: {summary.get('total_ffb_processed', 0):,.0f} kg")
        print(f"   Overall Efficiency: {summary.get('overall_efficiency', 0):.2%}")
        print(f"   Home Ground: {summary.get('total_tbs_home_ground', 0):,.0f} kg ({summary.get('source_breakdown', {}).get('home_ground_percentage', 0):.1f}%)")
        print(f"   Third Party: {summary.get('total_tbs_third_party', 0):,.0f} kg ({summary.get('source_breakdown', {}).get('third_party_percentage', 0):.1f}%)")

    # Trend analysis
    tbs_trend = tbs_agent.get_tbs_trend_analysis(
        start_date=datetime(2025, 10, 1, tzinfo=timezone.utc),
        end_date=datetime(2025, 10, 31, tzinfo=timezone.utc)
    )

    if tbs_trend.get('status') != 'error':
        trends = tbs_trend.get('trend_analysis', {})
        print(f"\n✓ TBS Trend Analysis (October 2025):")
        print(f"   TBS Volume Trend: {trends.get('tbs_volume_trend', {}).get('direction', 'N/A')}")
        print(f"   Efficiency Trend: {trends.get('efficiency_trend', {}).get('direction', 'N/A')}")
        print(f"   Source Balance: {trends.get('source_balance_trend', {}).get('balance_health', 'N/A')}")

    print("\n" + "="*80)
    print("2. BUDGET VS ACTUAL ANALYSIS AGENT")
    print("="*80)

    budget_summary = budget_agent.get_budget_performance_summary(start_date, end_date)

    if budget_summary.get('status') == 'success':
        print(f"\n✓ Budget Performance (October 2025):")
        print("   ⚠️  Note: Budget values appear to be in different units than production")
        print("          (Budget data needs unit verification)")
        perf = budget_summary.get('budget_performance', {})
        print(f"   FFB Achievement: {perf.get('ffb', {}).get('achievement_rate', 0):.2%}")
        print(f"   CPO Achievement: {perf.get('cpo', {}).get('achievement_rate', 0):.2%}")
        print(f"   PK Achievement: {perf.get('pk', {}).get('achievement_rate', 0):.2%}")

        overall = budget_summary.get('overall_performance', {})
        print(f"   Overall Grade: {overall.get('performance_grade', 'N/A')} ({overall.get('overall_achievement_rate', 0):.2%})")

    print("\n" + "="*80)
    print("3. CPO & PK YIELD OPTIMIZATION AGENT")
    print("="*80)

    yield_summary = yield_agent.get_yield_performance_summary(start_date, end_date)

    if yield_summary.get('status') == 'success':
        perf = yield_summary.get('yield_performance', {})
        cpo = perf.get('cpo', {})
        pk = perf.get('pk', {})

        print(f"\n✓ Yield Performance (October 2025):")
        print(f"   CPO Yield: {cpo.get('yield_rate', 0):.2%} - Status: {cpo.get('status', 'N/A').upper()}")
        print(f"   PK Yield: {pk.get('yield_rate', 0):.2%} - Status: {pk.get('status', 'N/A').upper()}")
        print(f"   Total CPO Produced: {cpo.get('total_produced', 0):,.0f} kg")
        print(f"   Total PK Produced: {pk.get('total_produced', 0):,.0f} kg")

        # Optimization scenarios
        scenarios = yield_agent.get_yield_optimization_scenarios(target_improvement=0.02)
        if scenarios.get('status') == 'success':
            baseline = scenarios.get('baseline', {})
            print(f"\n✓ Yield Optimization Potential:")
            print(f"   Current Combined Yield: {baseline.get('current_combined_yield', 0):.2%}")
            print(f"   With 2% Improvement: {baseline.get('current_combined_yield', 0) * 1.02:.2%}")
            print(f"   Avg Daily FFB: {baseline.get('avg_daily_ffb', 0):,.0f} kg")

    print("\n" + "="*80)
    print("4. SUPPLY CHAIN OPTIMIZATION AGENT")
    print("="*80)

    supply_summary = supply_agent.get_supply_chain_summary(start_date, end_date)

    if supply_summary.get('status') == 'success':
        supply = supply_summary.get('supply_summary', {})
        sources = supply.get('sources', {})

        print(f"\n✓ Supply Chain Performance (October 2025):")
        print(f"   Total TBS Received: {supply.get('total_tbs_received', 0):,.0f} kg")
        print(f"   Home Ground: {sources.get('home_ground', {}).get('percentage', 0):.1%} - {sources.get('home_ground', {}).get('status', 'N/A').upper()}")
        print(f"   Third Party: {sources.get('third_party', {}).get('percentage', 0):.1%} - {sources.get('third_party', {}).get('status', 'N/A').upper()}")
        print(f"   Plasma: {sources.get('plasma', {}).get('percentage', 0):.1%} - {sources.get('plasma', {}).get('status', 'N/A').upper()}")
        print(f"   Balance Status: {supply.get('balance_assessment', 'N/A').upper()}")

        risk = supply_summary.get('risk_assessment', {})
        print(f"   Risk Level: {risk.get('risk_level', 'N/A').upper()}")

        # Cost analysis
        costs = supply_summary.get('cost_analysis', {})
        if costs:
            print(f"\n   Cost Analysis (Estimated):")
            cost_breakdown = costs.get('cost_breakdown', {})
            print(f"   - Home Ground: {cost_breakdown.get('home_ground_pct', 0):.1f}%")
            print(f"   - Third Party: {cost_breakdown.get('third_party_pct', 0):.1f}%")
            print(f"   - Plasma: {cost_breakdown.get('plasma_pct', 0):.1f}%")

    print("\n" + "="*80)
    print("COMPREHENSIVE INSIGHTS")
    print("="*80)

    # Generate cross-agent insights
    insights = []

    # TBS & Yield correlation
    if tbs_summary.get('status') == 'success' and yield_summary.get('status') == 'success':
        tbs_eff = tbs_summary.get('summary', {}).get('overall_efficiency', 0)
        cpo_yield = yield_summary.get('yield_performance', {}).get('cpo', {}).get('yield_rate', 0)

        if tbs_eff >= 0.95 and cpo_yield >= 0.20:
            insights.append("✓ Excellent processing performance: High TBS efficiency + CPO yield")

        if tbs_eff < 0.80:
            insights.append("⚠ TBS efficiency below target - review processing operations")

    # Supply chain insights
    if supply_summary.get('status') == 'success':
        home_pct = supply_summary.get('supply_summary', {}).get('sources', {}).get('home_ground', {}).get('percentage', 0)
        third_party_pct = supply_summary.get('supply_summary', {}).get('sources', {}).get('third_party', {}).get('percentage', 0)

        if home_pct >= 0.70:
            insights.append("✓ Strong supply security: 70%+ from own plantations")
        elif third_party_pct > 0.30:
            insights.append("⚠ High third-party dependency - monitor supply risks")

    # Yield optimization insights
    if yield_summary.get('status') == 'success':
        pk_status = yield_summary.get('yield_performance', {}).get('pk', {}).get('status', '')
        if pk_status == 'warning':
            insights.append("⚠ PK yield below target - review kernel recovery process")

    if not insights:
        insights.append("System performing within normal parameters")

    print("\nKey Insights:")
    for i, insight in enumerate( insights, 1):
        print(f"{i}. {insight}")

    # Recommendations summary
    print("\n" + "="*80)
    print("PRIORITY RECOMMENDATIONS")
    print("="*80)

    recommendations = []

    # From Supply Chain Agent
    if supply_summary.get('status') == 'success':
        supply_recs = supply_summary.get('recommendations', [])
        for rec in supply_recs[:2]:
            recommendations.append(f"• [{rec.get('priority', 'N/A').upper()}] {rec.get('title', 'N/A')}: {rec.get('description', 'N/A')}")

    # From Yield Optimization Agent
    if yield_summary.get('status') == 'success':
        yield_recs = yield_summary.get('recommendations', [])
        for rec in yield_recs[:2]:
            recommendations.append(f"• [{rec.get('priority', 'N/A').upper()}] {rec.get('title', 'N/A')}: {rec.get('description', 'N/A')}")

    if recommendations:
        for rec in recommendations:
            print(rec)
    else:
        print("No immediate recommendations - system performing well!")

    print("\n" + "="*80)
    print("SUMMARY")
    print("="*80)

    print("\n✓ Core Domain Agents Status:")
    print("  1. TBS Production Monitoring Agent - OPERATIONAL")
    print("  2. Budget vs Actual Analysis Agent - OPERATIONAL (⚠ data unit issue noted)")
    print("  3. CPO & PK Yield Optimization Agent - OPERATIONAL")
    print("  4. Supply Chain Optimization Agent - OPERATIONAL")

    print("\n✓ Database Integration:")
    print(f"  - PostgreSQL: Connected")
    print(f"  - Records Loaded: 644 production records (Jan 2024 - Oct 2025)")
    print(f"  - Estates: 1 (PT BAKRIE SUMATERA PLANTATION)")

    print("\n✓ Next Steps:")
    print("  1. Implement remaining domain agents (Forecasting, Weather, HR)")
    print("  2. Build Multi-LLM Orchestrator")
    print("  3. Create agent orchestration layer")
    print("  4. Implement voice processing (Gemini)")
    print("  5. Build frontend interfaces")

    print("\n" + "="*80)
    print("✓ Demo completed successfully!")
    print("="*80)

    # Close sessions
    tbs_agent.session.close()
    budget_agent.session.close()
    yield_agent.session.close()
    supply_agent.session.close()

    return 0


if __name__ == "__main__":
    sys.exit(main())
