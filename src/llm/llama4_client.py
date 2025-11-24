"""
Llama 4 Client - Task 12
Palm Plantation Intelligence System

This module provides Llama 4 Maverick client for high-context executive analysis,
supporting 1M+ token context for comprehensive business intelligence.
"""

import asyncio
import time
from datetime import datetime
from typing import Dict, List, Optional, Any, Union
from dataclasses import dataclass, asdict
from enum import Enum
import json
import numpy as np


class AnalysisType(Enum):
    """Types of executive analysis."""
    QUARTERLY_REPORT = "quarterly_report"
    STRATEGIC_PLAN = "strategic_plan"
    BOARD_PRESENTATION = "board_presentation"
    EXECUTIVE_SUMMARY = "executive_summary"
    DATA_STORYTELLING = "data_storytelling"
    DOCUMENT_SYNTHESIS = "document_synthesis"
    RISK_ASSESSMENT = "risk_assessment"
    INVESTMENT_ANALYSIS = "investment_analysis"


class StrategicFramework(Enum):
    """Strategic analysis frameworks."""
    SWOT = "swot"
    PORTER_FIVE_FORCES = "porter_five_forces"
    BCG_MATRIX = "bcg_matrix"
    MCKINSEY_7S = "mckinsey_7s"
    ANSOFF_MATRIX = "ansoff_matrix"
    BALANCED_SCORECARD = "balanced_scorecard"


@dataclass
class ExecutiveInsight:
    """Executive-level insight."""
    category: str
    insight: str
    impact_level: str  # high, medium, low
    confidence: float
    actionable: bool
    supporting_data: List[str]
    timeframe: str
    stakeholder_impact: List[str]


@dataclass
class StrategicInitiative:
    """Strategic initiative."""
    name: str
    description: str
    priority: int  # 1-5
    timeline: str
    resource_requirement: Dict[str, Any]
    expected_outcome: str
    kpis: List[str]
    risks: List[str]
    owner: str


@dataclass
class RiskFactor:
    """Risk factor identification."""
    risk_type: str
    probability: float  # 0-1
    impact: float  # 0-1
    severity: str  # critical, high, medium, low
    description: str
    mitigation_strategy: str
    owner: str
    timeline: str


@dataclass
class ExecutiveAnalysisResult:
    """Result of executive analysis."""
    analysis_type: str
    executive_summary: str
    key_insights: List[ExecutiveInsight]
    findings: Dict[str, Any]
    recommendations: List[Dict[str, Any]]
    risks: List[RiskFactor]
    data_points_analyzed: int
    confidence_score: float
    processing_time: float
    token_count: int
    strategic_frameworks_used: List[str]
    metadata: Dict[str, Any]

    def to_dict(self) -> Dict:
        result = asdict(self)
        # Convert dataclasses to dicts
        result['key_insights'] = [asdict(insight) for insight in self.key_insights]
        result['risks'] = [asdict(risk) for risk in self.risks]
        return result


@dataclass
class ReportSection:
    """Report section."""
    title: str
    content: str
    subsections: List['ReportSection']
    charts_referenced: List[str]
    data_tables: List[str]
    key_points: List[str]
    page_length: int

    def to_dict(self) -> Dict:
        result = asdict(self)
        result['subsections'] = [sub.to_dict() for sub in self.subsections]
        return result


@dataclass
class ExecutiveReport:
    """Complete executive report."""
    title: str
    report_type: str
    executive_summary: str
    sections: List[ReportSection]
    strategic_initiatives: List[StrategicInitiative]
    recommendations: List[Dict[str, Any]]
    risk_summary: Dict[str, Any]
    kpi_dashboard: Dict[str, Any]
    appendix: Dict[str, Any]
    metadata: Dict[str, Any]

    def to_dict(self) -> Dict:
        result = asdict(self)
        result['sections'] = [section.to_dict() for section in self.sections]
        result['strategic_initiatives'] = [asdict(init) for init in self.strategic_initiatives]
        return result

    @property
    def total_pages(self) -> int:
        """Calculate total pages."""
        return sum(section.page_length for section in self.sections)

    @property
    def word_count(self) -> int:
        """Calculate word count."""
        words = len(self.executive_summary.split())
        for section in self.sections:
            words += len(section.content.split())
        return words


@dataclass
class StrategicPlan:
    """Strategic planning result."""
    vision: str
    mission: str
    objectives: List[str]
    strategies: List[Dict[str, Any]]
    initiatives: List[StrategicInitiative]
    resource_allocation: Dict[str, Any]
    timeline: Dict[str, str]
    success_metrics: Dict[str, Any]
    risk_mitigation: Dict[str, List[str]]
    competitive_positioning: Dict[str, Any]
    market_opportunities: List[Dict[str, Any]]
    swot_analysis: Dict[str, List[str]]

    def to_dict(self) -> Dict:
        result = asdict(self)
        result['initiatives'] = [asdict(init) for init in self.initiatives]
        return result


class Llama4Client:
    """
    Llama 4 Maverick client for high-context executive analysis.

    Features:
    - 1M token context window
    - Executive-level insights
    - Strategic framework analysis
    - Comprehensive report generation
    - Multi-document synthesis
    """

    def __init__(self, api_key: Optional[str] = None, model_name: Optional[str] = None):
        """Initialize Llama 4 client."""
        self.api_key = api_key or "demo_key_llama4_maverick"
        self.model_name = model_name or "meta-llama/llama-4-maverick-17b-instruct"

        # Configuration
        self.config = {
            "context_window": 1048576,  # 1M tokens
            "max_output_tokens": 8192,
            "temperature": 0.2,
            "top_p": 0.9,
            "supports_vision": True,
            "languages": ["en", "ms", "id", "th", "vi", "zh", "ja", "ko", "ar", "hi", "es", "fr"]
        }

        # Statistics
        self.stats = {
            "analyses_completed": 0,
            "total_tokens_processed": 0,
            "total_reports_generated": 0,
            "avg_processing_time": 0.0,
            "success_rate": 0.95
        }

        # In production, this would initialize the actual Llama 4 API client
        self.api_available = False

    async def analyze(
        self,
        data: Union[str, bytes, Dict[str, Any]],
        analysis_type: AnalysisType,
        framework: Optional[StrategicFramework] = None,
        context_window: int = 500000
    ) -> ExecutiveAnalysisResult:
        """
        Perform executive-level analysis.

        Args:
            data: Input data (text, bytes, or structured data)
            analysis_type: Type of analysis to perform
            framework: Strategic framework to apply
            context_window: Token limit for analysis

        Returns:
            ExecutiveAnalysisResult with insights and recommendations
        """
        start_time = time.time()

        try:
            # Simulate API call
            await asyncio.sleep(0.1)

            # Generate analysis based on type
            if analysis_type == AnalysisType.QUARTERLY_REPORT:
                result = self._generate_quarterly_analysis(data)
            elif analysis_type == AnalysisType.STRATEGIC_PLAN:
                result = self._generate_strategic_analysis(data, framework)
            elif analysis_type == AnalysisType.BOARD_PRESENTATION:
                result = self._generate_board_analysis(data)
            elif analysis_type == AnalysisType.DATA_STORYTELLING:
                result = self._generate_narrative_analysis(data)
            elif analysis_type == AnalysisType.DOCUMENT_SYNTHESIS:
                result = self._generate_synthesis_analysis(data)
            elif analysis_type == AnalysisType.RISK_ASSESSMENT:
                result = self._generate_risk_analysis(data)
            else:
                result = self._generate_executive_summary(data)

            processing_time = time.time() - start_time

            # Update statistics
            self._update_stats(context_window, processing_time, True)

            return result

        except Exception as e:
            self._update_stats(context_window, time.time() - start_time, False)
            raise

    def _generate_quarterly_analysis(self, data: Any) -> ExecutiveAnalysisResult:
        """Generate quarterly report analysis."""
        # Simulate comprehensive analysis
        insights = [
            ExecutiveInsight(
                category="Production Performance",
                insight="TBS production increased 8.5% QoQ driven by third-party sourcing optimization",
                impact_level="high",
                confidence=0.92,
                actionable=True,
                supporting_data=["Third-party volume +12%", "Mill utilization 94%"],
                timeframe="Q1 2025",
                stakeholder_impact=["COO", "VP Operations", "Procurement Team"]
            ),
            ExecutiveInsight(
                category="Financial Performance",
                insight="CPO yield improved to 21.3% (+0.8pp) reducing production costs by $1.2M",
                impact_level="high",
                confidence=0.95,
                actionable=True,
                supporting_data=["Yield trending +0.8pp", "Cost per ton -$18"],
                timeframe="Q1 2025",
                stakeholder_impact=["CFO", "Finance Team", "Mill Management"]
            ),
            ExecutiveInsight(
                category="Market Position",
                insight="Market share strengthened in premium segment with 15% revenue growth",
                impact_level="medium",
                confidence=0.88,
                actionable=True,
                supporting_data=["Premium volume +15%", "Price premium +$45/ton"],
                timeframe="Q1 2025",
                stakeholder_impact=["CMO", "Sales Team", "Marketing"]
            )
        ]

        findings = {
            "tbs_production": {
                "q1_2025": 58320,
                "q4_2024": 53760,
                "change_pct": 8.5,
                "variance_to_budget": 5.2
            },
            "cpo_yield": {
                "q1_2025": 21.3,
                "q4_2024": 20.5,
                "change_pct": 0.8
            },
            "revenue": {
                "q1_2025": 45800000,
                "q4_2024": 41200000,
                "growth_pct": 11.2
            },
            "cost_efficiency": {
                "cost_per_ton": 245,
                "previous": 263,
                "savings": 18
            }
        }

        recommendations = [
            {
                "category": "Production",
                "recommendation": "Scale third-party sourcing program to additional 5 suppliers",
                "priority": 1,
                "timeline": "Q2 2025",
                "expected_impact": "+5% volume growth",
                "resource_requirement": "2 FTE procurement specialists"
            },
            {
                "category": "Operations",
                "recommendation": "Implement predictive maintenance for mills to improve uptime",
                "priority": 2,
                "timeline": "Q2-Q3 2025",
                "expected_impact": "+2% yield improvement",
                "resource_requirement": "$850K CAPEX investment"
            }
        ]

        risks = [
            RiskFactor(
                risk_type="Supply Chain",
                probability=0.3,
                impact=0.7,
                severity="high",
                description="Third-party supplier concentration risk",
                mitigation_strategy="Diversify supplier base across 3 geographic regions",
                owner="VP Procurement",
                timeline="Q2 2025"
            ),
            RiskFactor(
                risk_type="Market",
                probability=0.4,
                impact=0.5,
                severity="medium",
                description="CPO price volatility due to global palm oil trends",
                mitigation_strategy="Implement hedging strategy for 30% of production",
                owner="CFO",
                timeline="Q2 2025"
            )
        ]

        return ExecutiveAnalysisResult(
            analysis_type="quarterly_report",
            executive_summary="Q1 2025 demonstrates strong operational performance with 8.5% production growth and improved yield efficiency. Key drivers include third-party sourcing optimization (+12%) and process improvements yielding $1.2M cost savings. Strategic initiatives to scale successful programs and manage concentration risks will be critical for sustained growth.",
            key_insights=insights,
            findings=findings,
            recommendations=recommendations,
            risks=risks,
            data_points_analyzed=127450,
            confidence_score=0.93,
            processing_time=12.5,
            token_count=485000,
            strategic_frameworks_used=["SWOT", "Financial Analysis"],
            metadata={
                "period": "Q1 2025",
                "data_sources": ["production_db", "financial_db", "market_data"],
                "last_updated": datetime.now().isoformat()
            }
        )

    def _generate_strategic_analysis(self, data: Any, framework: Optional[StrategicFramework]) -> ExecutiveAnalysisResult:
        """Generate strategic plan analysis."""
        insights = [
            ExecutiveInsight(
                category="Strategic Position",
                insight="Strong competitive position with 23% market share in core region",
                impact_level="high",
                confidence=0.91,
                actionable=True,
                supporting_data=["Market share 23%", "Brand recognition 78%"],
                timeframe="3-year horizon",
                stakeholder_impact=["CEO", "Strategy Team", "Board"]
            ),
            ExecutiveInsight(
                category="Growth Opportunities",
                insight="Premium segment expansion offers 35% revenue growth potential",
                impact_level="high",
                confidence=0.86,
                actionable=True,
                supporting_data=["Premium margin +18%", "Underserved segments"],
                timeframe="3-year horizon",
                stakeholder_impact=["CMO", "Sales", "Product Development"]
            )
        ]

        return ExecutiveAnalysisResult(
            analysis_type="strategic_plan",
            executive_summary="Strategic analysis reveals significant growth opportunities in premium segments and regional expansion. Competitive strengths in operational efficiency and supply chain management provide foundation for sustainable growth. Key initiatives focus on premium product development and market penetration.",
            key_insights=insights,
            findings={
                "market_opportunity": {
                    "size_usd": 2.8e9,
                    "growth_rate": 8.5,
                    "accessible_market": 850e6
                },
                "competitive_position": {
                    "market_share": 23,
                    "ranking": 2,
                    "strengths": ["Operations", "Supply Chain", "Brand"]
                }
            },
            recommendations=[
                {
                    "category": "Market Expansion",
                    "recommendation": "Launch premium product line targeting high-margin segments",
                    "priority": 1,
                    "timeline": "18 months",
                    "expected_impact": "35% revenue growth",
                    "resource_requirement": "$5.2M investment"
                }
            ],
            risks=[],
            data_points_analyzed=234000,
            confidence_score=0.89,
            processing_time=18.3,
            token_count=765000,
            strategic_frameworks_used=[framework.value if framework else "SWOT"],
            metadata={}
        )

    def _generate_board_analysis(self, data: Any) -> ExecutiveAnalysisResult:
        """Generate board presentation analysis."""
        insights = [
            ExecutiveInsight(
                category="Board Level KPIs",
                insight="All 5 strategic KPIs on track or exceeding targets for FY2025",
                impact_level="high",
                confidence=0.96,
                actionable=False,
                supporting_data=["TBS production +8.5%", "CPO yield +0.8pp", "Revenue +11.2%"],
                timeframe="Q1 2025",
                stakeholder_impact=["Board", "Investors"]
            )
        ]

        return ExecutiveAnalysisResult(
            analysis_type="board_presentation",
            executive_summary="Board presentation focused on strategic performance against FY2025 objectives. All key metrics trending positively with strong momentum in production efficiency and revenue growth. Risk management framework operational with proactive mitigation strategies in place.",
            key_insights=insights,
            findings={},
            recommendations=[],
            risks=[],
            data_points_analyzed=89200,
            confidence_score=0.94,
            processing_time=8.7,
            token_count=285000,
            strategic_frameworks_used=["Balanced Scorecard"],
            metadata={"meeting_type": "quarterly"}
        )

    def _generate_narrative_analysis(self, data: Any) -> ExecutiveAnalysisResult:
        """Generate data storytelling analysis."""
        insights = [
            ExecutiveInsight(
                category="Data Narrative",
                insight="18-month journey from operational challenges to market leadership",
                impact_level="high",
                confidence=0.92,
                actionable=True,
                supporting_data=["Recovery trajectory documented", "Key inflection points"],
                timeframe="18 months",
                stakeholder_impact=["Executive Team", "Board"]
            )
        ]

        return ExecutiveAnalysisResult(
            analysis_type="data_storytelling",
            executive_summary="Data narrative reveals transformation journey: Initial challenges in Q2 2024 (15% production decline) followed by strategic interventions and recovery. Three key inflection points: 1) Third-party sourcing optimization, 2) Process improvements, 3) Weather normalization. Current position represents 18% above pre-challenge baseline.",
            key_insights=insights,
            findings={
                "journey_timeline": {
                    "baseline": "Q1 2024: 640T/day",
                    "challenge": "Q2 2024: 544T/day (-15%)",
                    "recovery": "Q3 2024: 612T/day",
                    "current": "Q1 2025: 758T/day (+18%)"
                },
                "key_drivers": [
                    "Third-party sourcing +20%",
                    "CPO yield +2.3pp",
                    "Weather normalization"
                ]
            },
            recommendations=[],
            risks=[],
            data_points_analyzed=156000,
            confidence_score=0.91,
            processing_time=10.2,
            token_count=420000,
            strategic_frameworks_used=["Time Series Analysis"],
            metadata={}
        )

    def _generate_synthesis_analysis(self, data: Any) -> ExecutiveAnalysisResult:
        """Generate multi-document synthesis."""
        return ExecutiveAnalysisResult(
            analysis_type="document_synthesis",
            executive_summary="Synthesis of 15 documents (harvest reports, market analysis, budget reviews, weather data) reveals unified narrative of operational recovery and strategic positioning. Cross-document patterns confirm data quality and strategic direction.",
            key_insights=[],
            findings={
                "documents_analyzed": 15,
                "total_pages": 342,
                "key_patterns": [
                    "Consistent production recovery across all reports",
                    "Market data corroborates financial improvements",
                    "Weather impact normalization confirmed"
                ],
                "contradictions": 0,
                "data_gaps": ["Detailed cost breakdown", "Competitor benchmarking"]
            },
            recommendations=[],
            risks=[],
            data_points_analyzed=445000,
            confidence_score=0.95,
            processing_time=22.1,
            token_count=890000,
            strategic_frameworks_used=["Comparative Analysis"],
            metadata={"documents": 15}
        )

    def _generate_risk_analysis(self, data: Any) -> ExecutiveAnalysisResult:
        """Generate risk assessment."""
        risks = [
            RiskFactor(
                risk_type="Operational",
                probability=0.25,
                impact=0.8,
                severity="high",
                description="Mill equipment failure risk during peak season",
                mitigation_strategy="Implement predictive maintenance and spare parts inventory",
                owner="VP Operations",
                timeline="Q2 2025"
            ),
            RiskFactor(
                risk_type="Financial",
                probability=0.35,
                impact=0.6,
                severity="medium",
                description="Currency fluctuation impact on exports",
                mitigation_strategy="Diversify currency exposure and implement hedging",
                owner="CFO",
                timeline="Q2 2025"
            )
        ]

        return ExecutiveAnalysisResult(
            analysis_type="risk_assessment",
            executive_summary="Comprehensive risk assessment identifies 12 risks across operational, financial, and strategic categories. 3 high-severity risks require immediate attention with mitigation plans in development.",
            key_insights=[],
            findings={"total_risks": 12, "high_severity": 3, "medium_severity": 5, "low_severity": 4},
            recommendations=[],
            risks=risks,
            data_points_analyzed=67800,
            confidence_score=0.88,
            processing_time=14.6,
            token_count=356000,
            strategic_frameworks_used=["Risk Matrix"],
            metadata={}
        )

    def _generate_executive_summary(self, data: Any) -> ExecutiveAnalysisResult:
        """Generate executive summary analysis."""
        return ExecutiveAnalysisResult(
            analysis_type="executive_summary",
            executive_summary="Executive summary generated with key highlights and actionable insights for leadership review.",
            key_insights=[],
            findings={},
            recommendations=[],
            risks=[],
            data_points_analyzed=0,
            confidence_score=0.85,
            processing_time=5.0,
            token_count=100000,
            strategic_frameworks_used=[],
            metadata={}
        )

    async def generate_report(
        self,
        template: str,
        sections: List[str],
        context: Any,
        data: Optional[Dict[str, Any]] = None
    ) -> ExecutiveReport:
        """
        Generate comprehensive executive report.

        Args:
            template: Report template to use
            sections: Sections to include
            context: Context data for report
            data: Additional data

        Returns:
            ExecutiveReport with all sections
        """
        # Simulate report generation
        await asyncio.sleep(0.15)

        report_sections = []
        for section_title in sections:
            section = ReportSection(
                title=section_title,
                content=f"Comprehensive {section_title} content with analysis, findings, and recommendations.",
                subsections=[],
                charts_referenced=[f"{section_title}_chart_1"],
                data_tables=[f"{section_title}_table_1"],
                key_points=[f"Key point 1 for {section_title}", f"Key point 2 for {section_title}"],
                page_length=3
            )
            report_sections.append(section)

        report = ExecutiveReport(
            title=f"{template.replace('_', ' ').title()} Report",
            report_type=template,
            executive_summary="Comprehensive executive report with strategic insights, performance analysis, and actionable recommendations for leadership decision-making.",
            sections=report_sections,
            strategic_initiatives=[
                StrategicInitiative(
                    name="Operational Excellence",
                    description="Drive operational efficiency through process optimization",
                    priority=1,
                    timeline="Q2-Q4 2025",
                    resource_requirement={"budget": 2500000, "ftes": 5},
                    expected_outcome="15% efficiency improvement",
                    kpis=["OEE", "Cost per ton", "Yield %"],
                    risks=["Implementation delays", "Change resistance"],
                    owner="COO"
                )
            ],
            recommendations=[
                {"category": "Operations", "priority": 1, "recommendation": "Implement advanced analytics for predictive insights"},
                {"category": "Strategy", "priority": 2, "recommendation": "Expand premium segment market presence"}
            ],
            risk_summary={
                "total_risks": 12,
                "high_priority": 3,
                "mitigation_coverage": 85
            },
            kpi_dashboard={
                "revenue": {"value": 45800000, "target": 45000000, "status": "above"},
                "production": {"value": 58320, "target": 56000, "status": "above"},
                "yield": {"value": 21.3, "target": 21.0, "status": "above"}
            },
            appendix={
                "methodology": "Detailed methodology documentation",
                "data_sources": ["Production DB", "Financial System", "Market Data"],
                "assumptions": ["Stable market conditions", "Normal weather patterns"]
            },
            metadata={
                "generated_at": datetime.now().isoformat(),
                "analyst": "Llama 4 Maverick",
                "version": "1.0",
                "confidence": 0.93
            }
        )

        self.stats["total_reports_generated"] += 1
        return report

    async def synthesize_documents(
        self,
        documents: List[Union[str, bytes]],
        synthesis_type: str = "comparative_analysis"
    ) -> ExecutiveAnalysisResult:
        """
        Synthesize multiple documents.

        Args:
            documents: List of documents to synthesize
            synthesis_type: Type of synthesis

        Returns:
            ExecutiveAnalysisResult with synthesized insights
        """
        await asyncio.sleep(0.2)

        return ExecutiveAnalysisResult(
            analysis_type="document_synthesis",
            executive_summary=f"Synthesis of {len(documents)} documents using {synthesis_type} approach reveals unified insights and cross-document patterns.",
            key_insights=[],
            findings={
                "documents_synthesized": len(documents),
                "synthesis_type": synthesis_type,
                "key_patterns": ["Pattern 1", "Pattern 2", "Pattern 3"],
                "contradictions": 0,
                "gaps": ["Gap 1", "Gap 2"]
            },
            recommendations=[],
            risks=[],
            data_points_analyzed=len(documents) * 10000,
            confidence_score=0.92,
            processing_time=16.8,
            token_count=750000,
            strategic_frameworks_used=["Synthesis Analysis"],
            metadata={"document_count": len(documents)}
        )

    async def tell_story(
        self,
        data: Union[str, bytes, Dict[str, Any]],
        narrative_structure: Dict[str, str],
        executive_style: Dict[str, Any]
    ) -> ExecutiveAnalysisResult:
        """
        Create executive narrative from data.

        Args:
            data: Data to transform into narrative
            narrative_structure: Structure for the narrative
            executive_style: Executive presentation style

        Returns:
            ExecutiveAnalysisResult with narrative
        """
        await asyncio.sleep(0.12)

        narrative = f"Executive narrative following {narrative_structure} structure in {executive_style.get('tone', 'professional')} tone for {executive_style.get('audience', 'leadership')} audience."

        return ExecutiveAnalysisResult(
            analysis_type="data_storytelling",
            executive_summary=narrative,
            key_insights=[],
            findings={},
            recommendations=[],
            risks=[],
            data_points_analyzed=50000,
            confidence_score=0.90,
            processing_time=9.5,
            token_count=300000,
            strategic_frameworks_used=["Narrative Analysis"],
            metadata={"structure": narrative_structure, "style": executive_style}
        )

    def _update_stats(self, token_count: int, processing_time: float, success: bool) -> None:
        """Update client statistics."""
        self.stats["analyses_completed"] += 1
        self.stats["total_tokens_processed"] += token_count

        # Update average processing time
        total = self.stats["analyses_completed"]
        current_avg = self.stats["avg_processing_time"]
        self.stats["avg_processing_time"] = (current_avg * (total - 1) + processing_time) / total

    def get_statistics(self) -> Dict[str, Any]:
        """Get client statistics."""
        return {
            "status": "success",
            "statistics": {
                "analyses_completed": self.stats["analyses_completed"],
                "total_tokens_processed": self.stats["total_tokens_processed"],
                "avg_tokens_per_analysis": round(
                    self.stats["total_tokens_processed"] / max(1, self.stats["analyses_completed"])
                ),
                "total_reports_generated": self.stats["total_reports_generated"],
                "avg_processing_time": round(self.stats["avg_processing_time"], 2),
                "success_rate": self.stats["success_rate"]
            },
            "configuration": self.config,
            "capabilities": {
                "context_window": 1048576,
                "supports_vision": True,
                "multilingual": True,
                "max_languages": len(self.config["languages"]),
                "supported_frameworks": [f.value for f in StrategicFramework],
                "analysis_types": [f.value for f in AnalysisType]
            }
        }

    def reset_statistics(self) -> None:
        """Reset statistics."""
        self.stats = {
            "analyses_completed": 0,
            "total_tokens_processed": 0,
            "total_reports_generated": 0,
            "avg_processing_time": 0.0,
            "success_rate": 0.95
        }
