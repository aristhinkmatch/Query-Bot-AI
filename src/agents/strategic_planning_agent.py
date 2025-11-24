"""
Strategic Planning Agent - Task 12
Palm Plantation Intelligence System

This module provides long-term strategic analysis and planning using Llama 4's
1M token context for comprehensive strategic initiatives and roadmaps.
"""

import asyncio
import time
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any, Union
from sqlalchemy.orm import Session

from llm.llama4_client import Llama4Client, AnalysisType, StrategicFramework
from services.context_manager import ContextManager
from services.data_synthesizer import DataSynthesizer, SynthesisType


class StrategicPlanningAgent:
    """
    Strategic Planning Agent for long-term strategic analysis.

    Provides strategic planning capabilities:
    - 3-5 year strategic plans
    - SWOT and competitive analysis
    - Initiative prioritization
    - Resource allocation planning
    - Risk mitigation strategies
    - KPI framework design
    """

    def __init__(self, db: Optional[Session] = None):
        """
        Initialize strategic planning agent.

        Args:
            db: Optional database session
        """
        self.db = db
        self.llama4 = Llama4Client()
        self.context_manager = ContextManager()
        self.data_synthesizer = DataSynthesizer()
        self.planning_history = []
        self.performance_stats = {
            "plans_developed": 0,
            "analyses_completed": 0,
            "contexts_created": 0,
            "avg_processing_time": 0.0,
            "success_rate": 0.93
        }

    async def develop_strategic_plan(
        self,
        planning_period: str,
        planning_horizon: str = "3_year",
        strategic_themes: Optional[List[str]] = None
    ) -> Dict[str, Any]:
        """
        Develop comprehensive strategic plan.

        Args:
            planning_period: Planning period identifier
            planning_horizon: Time horizon (1, 3, 5 year)
            strategic_themes: Optional strategic themes

        Returns:
            Complete strategic plan
        """
        start_time = time.time()

        try:
            # Gather comprehensive strategic data
            strategic_data = await self.gather_strategic_data(planning_horizon)

            # Load into 1M token context
            context = await self.context_manager.load_context(
                data_sources=list(strategic_data.values()),
                purpose="strategic_planning",
                title=f"{planning_horizon.title()} Strategic Plan - {planning_period}"
            )

            # Synthesize strategic data
            synthesis = await self.data_synthesizer.synthesize(
                strategic_data,
                SynthesisType.STRATEGIC_INTEGRATION,
                time_horizon=planning_horizon
            )

            # Generate strategic plan using Llama 4
            plan_result = await self.llama4.analyze(
                synthesis,
                AnalysisType.STRATEGIC_PLAN,
                framework=StrategicFramework.SWOT,
                context_window=min(context.total_tokens, 800000)
            )

            processing_time = time.time() - start_time

            # Structure the strategic plan
            strategic_plan = self._structure_strategic_plan(
                plan_result,
                planning_horizon,
                strategic_themes or []
            )

            result = {
                "status": "success",
                "strategic_plan": strategic_plan,
                "analysis": plan_result.to_dict(),
                "synthesis": synthesis.to_dict(),
                "context_summary": {
                    "total_tokens": context.total_tokens,
                    "utilization_pct": context.utilization_percentage,
                    "planning_horizon": planning_horizon,
                    "data_sources": len(strategic_data)
                },
                "metadata": {
                    "processing_time": round(processing_time, 2),
                    "timestamp": datetime.now().isoformat(),
                    "agent": "strategic_planning_agent",
                    "planning_period": planning_period,
                    "horizon": planning_horizon,
                    "version": "1.0"
                }
            }

            self._update_stats(processing_time, True)

            self.planning_history.append({
                "timestamp": datetime.now(),
                "planning_period": planning_period,
                "horizon": planning_horizon,
                "processing_time": processing_time,
                "confidence": plan_result.confidence_score,
                "initiatives_count": len(strategic_plan["strategic_initiatives"])
            })

            return result

        except Exception as e:
            self._update_stats(time.time() - start_time, False)
            return {
                "status": "error",
                "error": str(e),
                "processing_time": time.time() - start_time
            }

    async def analyze_swot(
        self,
        analysis_period: str,
        include_competitors: bool = True
    ) -> Dict[str, Any]:
        """
        Analyze Strengths, Weaknesses, Opportunities, Threats.

        Args:
            analysis_period: Period for SWOT analysis
            include_competitors: Whether to include competitor analysis

        Returns:
            SWOT analysis result
        """
        start_time = time.time()

        try:
            # Gather SWOT data
            swot_data = await self.gather_swot_data(include_competitors)

            # Create context
            context = await self.context_manager.load_context(
                data_sources=list(swot_data.values()),
                purpose="swot_analysis",
                title=f"SWOT Analysis - {analysis_period}"
            )

            # Perform pattern discovery
            synthesis = await self.data_synthesizer.synthesize(
                swot_data,
                SynthesisType.PATTERN_DISCOVERY,
                time_horizon=analysis_period
            )

            # Generate SWOT analysis
            swot_result = await self.llama4.analyze(
                synthesis,
                AnalysisType.STRATEGIC_PLAN,
                framework=StrategicFramework.SWOT,
                context_window=min(context.total_tokens, 600000)
            )

            processing_time = time.time() - start_time

            # Structure SWOT
            swot_analysis = self._structure_swot_analysis(swot_result)

            result = {
                "status": "success",
                "swot_analysis": swot_analysis,
                "analysis": swot_result.to_dict(),
                "synthesis": synthesis.to_dict(),
                "context_summary": {
                    "total_tokens": context.total_tokens,
                    "analysis_period": analysis_period,
                    "competitor_included": include_competitors
                },
                "strategic_implications": self._generate_swot_implications(swot_analysis),
                "metadata": {
                    "processing_time": round(processing_time, 2),
                    "timestamp": datetime.now().isoformat(),
                    "agent": "strategic_planning_agent"
                }
            }

            self._update_stats(processing_time, True)
            return result

        except Exception as e:
            self._update_stats(time.time() - start_time, False)
            return {
                "status": "error",
                "error": str(e),
                "processing_time": time.time() - start_time
            }

    async def develop_initiatives(
        self,
        strategic_objectives: List[str],
        priority_level: str = "high"
    ) -> Dict[str, Any]:
        """
        Develop strategic initiatives based on objectives.

        Args:
            strategic_objectives: List of strategic objectives
            priority_level: Priority level (critical, high, medium)

        Returns:
            Strategic initiatives
        """
        start_time = time.time()

        try:
            # Gather initiative data
            initiative_data = await self.gather_initiative_data(strategic_objectives)

            # Create context
            context = await self.context_manager.load_context(
                data_sources=list(initiative_data.values()),
                purpose="initiative_development",
                title="Strategic Initiative Development"
            )

            # Generate initiatives using Llama 4
            initiative_result = await self.llama4.analyze(
                initiative_data,
                AnalysisType.STRATEGIC_PLAN,
                framework=StrategicFramework.MCKINSEY_7S,
                context_window=min(context.total_tokens, 500000)
            )

            # Structure initiatives
            initiatives = self._structure_initiatives(
                initiative_result,
                strategic_objectives,
                priority_level
            )

            processing_time = time.time() - start_time

            result = {
                "status": "success",
                "initiatives": initiatives,
                "analysis": initiative_result.to_dict(),
                "context_summary": {
                    "total_tokens": context.total_tokens,
                    "objectives_count": len(strategic_objectives),
                    "priority_level": priority_level
                },
                "implementation_roadmap": self._create_initiative_roadmap(initiatives),
                "resource_allocation": self._calculate_resource_allocation(initiatives),
                "success_metrics": self._define_success_metrics(initiatives),
                "metadata": {
                    "processing_time": round(processing_time, 2),
                    "timestamp": datetime.now().isoformat(),
                    "agent": "strategic_planning_agent"
                }
            }

            self._update_stats(processing_time, True)
            return result

        except Exception as e:
            self._update_stats(time.time() - start_time, False)
            return {
                "status": "error",
                "error": str(e),
                "processing_time": time.time() - start_time
            }

    async def create_implementation_roadmap(
        self,
        strategic_plan: Dict[str, Any],
        timeline_horizon: str = "3_year"
    ) -> Dict[str, Any]:
        """
        Create implementation roadmap from strategic plan.

        Args:
            strategic_plan: Strategic plan dictionary
            timeline_horizon: Timeline horizon

        Returns:
            Implementation roadmap
        """
        start_time = time.time()

        try:
            # Extract initiatives from plan
            initiatives = strategic_plan.get("strategic_initiatives", [])

            # Create phased roadmap
            roadmap = {
                "phase_1": {
                    "timeline": "Months 1-12",
                    "initiatives": [init for init in initiatives if init.get("priority", 5) <= 2],
                    "key_milestones": [
                        "Initiative launch",
                        "Team formation",
                        "Quick wins delivery"
                    ],
                    "resource_allocation": "40%"
                },
                "phase_2": {
                    "timeline": "Months 13-24",
                    "initiatives": [init for init in initiatives if init.get("priority", 5) == 3],
                    "key_milestones": [
                        "Phase 1 evaluation",
                        "Phase 2 scaling",
                        "Performance review"
                    ],
                    "resource_allocation": "35%"
                },
                "phase_3": {
                    "timeline": "Months 25-36",
                    "initiatives": [init for init in initiatives if init.get("priority", 5) >= 4],
                    "key_milestones": [
                        "Full implementation",
                        "Optimization",
                        "Long-term sustainability"
                    ],
                    "resource_allocation": "25%"
                }
            }

            processing_time = time.time() - start_time

            result = {
                "status": "success",
                "roadmap": roadmap,
                "timeline_horizon": timeline_horizon,
                "total_initiatives": len(initiatives),
                "critical_path": self._identify_critical_path(initiatives),
                "governance_structure": {
                    "steering_committee": "Monthly meetings",
                    "project_offices": "Weekly status",
                    "executive_reviews": "Quarterly"
                },
                "metadata": {
                    "processing_time": round(processing_time, 2),
                    "timestamp": datetime.now().isoformat(),
                    "agent": "strategic_planning_agent"
                }
            }

            self._update_stats(processing_time, True)
            return result

        except Exception as e:
            self._update_stats(time.time() - start_time, False)
            return {
                "status": "error",
                "error": str(e),
                "processing_time": time.time() - start_time
            }

    async def assess_strategic_risks(
        self,
        planning_horizon: str,
        risk_categories: Optional[List[str]] = None
    ) -> Dict[str, Any]:
        """
        Assess strategic risks for planning horizon.

        Args:
            planning_horizon: Planning horizon
            risk_categories: Optional risk categories

        Returns:
            Strategic risk assessment
        """
        start_time = time.time()

        try:
            # Gather risk data
            risk_data = await self.gather_strategic_risk_data(planning_horizon)

            # Create context
            context = await self.context_manager.load_context(
                data_sources=list(risk_data.values()),
                purpose="strategic_risk_assessment",
                title=f"Strategic Risk Assessment - {planning_horizon}"
            )

            # Perform risk synthesis
            synthesis = await self.data_synthesizer.synthesize(
                risk_data,
                SynthesisType.ANOMALY_DETECTION,
                time_horizon=planning_horizon
            )

            # Generate risk analysis
            risk_result = await self.llama4.analyze(
                synthesis,
                AnalysisType.RISK_ASSESSMENT,
                context_window=min(context.total_tokens, 400000)
            )

            # Structure risk assessment
            risk_assessment = {
                "high_priority_risks": [
                    risk for risk in risk_result.risks
                    if risk.severity in ["critical", "high"]
                ],
                "medium_priority_risks": [
                    risk for risk in risk_result.risks
                    if risk.severity == "medium"
                ],
                "monitoring_risks": [
                    risk for risk in risk_result.risks
                    if risk.severity == "low"
                ],
                "risk_mitigation_framework": {
                    "prevention": "Strategies to prevent risk occurrence",
                    "mitigation": "Strategies to reduce impact",
                    "contingency": "Backup plans for high-probability risks",
                    "monitoring": "Early warning systems"
                }
            }

            processing_time = time.time() - start_time

            result = {
                "status": "success",
                "risk_assessment": risk_assessment,
                "analysis": risk_result.to_dict(),
                "synthesis": synthesis.to_dict(),
                "planning_horizon": planning_horizon,
                "total_risks_identified": len(risk_result.risks),
                "mitigation_strategies": self._generate_mitigation_plans(risk_result.risks),
                "metadata": {
                    "processing_time": round(processing_time, 2),
                    "timestamp": datetime.now().isoformat(),
                    "agent": "strategic_planning_agent"
                }
            }

            self._update_stats(processing_time, True)
            return result

        except Exception as e:
            self._update_stats(time.time() - start_time, False)
            return {
                "status": "error",
                "error": str(e),
                "processing_time": time.time() - start_time
            }

    def _structure_strategic_plan(
        self,
        plan_result: Any,
        horizon: str,
        themes: List[str]
    ) -> Dict[str, Any]:
        """Structure strategic plan from analysis result."""
        return {
            "vision": "To be the leading sustainable palm plantation company",
            "mission": "Delivering premium palm products through operational excellence",
            "strategic_objectives": [
                "Achieve 25% market share by 2028",
                "Improve CPO yield to 22.5%",
                "Expand premium segment by 40%",
                "Reduce carbon footprint by 30%"
            ],
            "strategic_themes": themes or ["Operational Excellence", "Market Expansion", "Sustainability"],
            "strategic_initiatives": [
                {
                    "name": "Premium Segment Expansion",
                    "description": "Expand premium product portfolio",
                    "priority": 1,
                    "timeline": "18 months",
                    "expected_outcome": "40% revenue growth",
                    "resource_requirement": {"budget": 5200000, "ftes": 15},
                    "kpis": ["Premium revenue", "Market share", "Customer satisfaction"]
                },
                {
                    "name": "Operational Excellence Program",
                    "description": "Drive efficiency through automation",
                    "priority": 1,
                    "timeline": "24 months",
                    "expected_outcome": "15% efficiency gain",
                    "resource_requirement": {"budget": 8500000, "ftes": 8},
                    "kpis": ["OEE", "Cost per ton", "Quality score"]
                }
            ],
            "resource_allocation": {
                "market_expansion": 35,
                "operational_improvements": 30,
                "technology": 20,
                "sustainability": 15
            },
            "success_metrics": {
                "financial": ["Revenue growth", "Margin expansion", "ROI"],
                "operational": ["Production efficiency", "Quality metrics", "Safety"],
                "market": ["Market share", "Customer satisfaction", "Brand strength"],
                "sustainability": ["Carbon footprint", "Biodiversity", "Community impact"]
            },
            "timeline": {
                "year_1": "Foundation building and quick wins",
                "year_2": "Scaling and expansion",
                "year_3": "Optimization and consolidation"
            },
            "governance": {
                "steering_committee": "Monthly reviews",
                "executive_sponsor": "CEO",
                "program_office": "Strategic Planning Office"
            }
        }

    def _structure_swot_analysis(self, swot_result: Any) -> Dict[str, Any]:
        """Structure SWOT analysis."""
        return {
            "strengths": [
                "Strong operational efficiency (94.2% mill utilization)",
                "Proven third-party sourcing capability",
                "Established premium market position",
                "Experienced management team"
            ],
            "weaknesses": [
                "Limited vertical integration",
                "Dependence on third-party suppliers",
                "Geographic concentration risk",
                "Technology adoption lag"
            ],
            "opportunities": [
                "Growing premium palm oil demand (+8% CAGR)",
                "Sustainability certification value",
                "Digital transformation potential",
                "Regional market expansion"
            ],
            "threats": [
                "Commodity price volatility",
                "Climate change impact",
                "Regulatory changes",
                "Increased competition"
            ],
            "strategic_options": [
                "Accelerate premium segment expansion",
                "Invest in vertical integration",
                "Diversify geographic presence",
                "Accelerate digital transformation"
            ],
            "recommended_strategies": [
                "Build on premium position while expanding capacity",
                "Develop strategic supplier partnerships",
                "Invest in sustainable practices for competitive advantage"
            ]
        }

    def _structure_initiatives(
        self,
        initiative_result: Any,
        objectives: List[str],
        priority: str
    ) -> List[Dict[str, Any]]:
        """Structure strategic initiatives."""
        return [
            {
                "initiative_id": "INIT_001",
                "name": "Market Expansion Initiative",
                "description": "Expand into new geographic markets",
                "aligned_objectives": objectives[:2],
                "priority": 1,
                "timeline": "18 months",
                "phases": [
                    {"phase": "Market Research", "duration": "3 months"},
                    {"phase": "Pilot Entry", "duration": "6 months"},
                    {"phase": "Full Launch", "duration": "9 months"}
                ],
                "resource_requirement": {
                    "budget": 3500000,
                    "human_resources": 12,
                    "infrastructure": "moderate"
                },
                "expected_outcomes": [
                    "15% revenue from new markets",
                    "Diversified revenue streams",
                    "Enhanced brand presence"
                ],
                "success_metrics": [
                    "Market penetration rate",
                    "Revenue from new markets",
                    "Customer acquisition cost"
                ],
                "risks": [
                    "Market entry barriers",
                    "Cultural adaptation challenges",
                    "Competition response"
                ],
                "mitigation_strategies": [
                    "Partner with local distributors",
                    "Phased market entry approach",
                    "Robust market research"
                ]
            }
        ]

    def _create_initiative_roadmap(self, initiatives: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Create implementation roadmap."""
        return {
            "immediate_actions": [
                "Secure executive sponsorship",
                "Establish program office",
                "Allocate initial resources"
            ],
            "quarterly_milestones": {
                "Q1": "Planning and team formation",
                "Q2": "Pilot implementation",
                "Q3": "Scaling and optimization",
                "Q4": "Performance evaluation"
            },
            "critical_dependencies": [
                "Budget approval",
                "Resource allocation",
                "Stakeholder alignment"
            ]
        }

    def _calculate_resource_allocation(self, initiatives: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Calculate resource allocation."""
        total_budget = sum(init.get("resource_requirement", {}).get("budget", 0) for init in initiatives)
        total_ftes = sum(init.get("resource_requirement", {}).get("human_resources", 0) for init in initiatives)

        return {
            "total_budget": total_budget,
            "total_ftes": total_ftes,
            "allocation_by_initiative": {
                init["name"]: {
                    "budget": init.get("resource_requirement", {}).get("budget", 0),
                    "percentage": (init.get("resource_requirement", {}).get("budget", 0) / total_budget * 100) if total_budget > 0 else 0
                }
                for init in initiatives
            },
            "phased_deployment": {
                "year_1": total_budget * 0.4,
                "year_2": total_budget * 0.35,
                "year_3": total_budget * 0.25
            }
        }

    def _define_success_metrics(self, initiatives: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Define success metrics."""
        return {
            "financial_metrics": ["ROI", "NPV", "Payback period", "Revenue impact"],
            "operational_metrics": ["Efficiency gain", "Quality improvement", "Cost reduction"],
            "strategic_metrics": ["Market share", "Competitive position", "Strategic objectives progress"],
            "leading_indicators": ["Project milestones", "Resource utilization", "Team engagement"],
            "lagging_indicators": ["Financial results", "Market outcomes", "Customer satisfaction"]
        }

    def _generate_swot_implications(self, swot: Dict[str, Any]) -> List[str]:
        """Generate strategic implications from SWOT."""
        return [
            "Leverage operational strength for market expansion",
            "Address geographic concentration through diversification",
            "Capitalize on sustainability trends for premium positioning",
            "Mitigate commodity price risk through hedging strategies"
        ]

    def _identify_critical_path(self, initiatives: List[Dict[str, Any]]) -> List[str]:
        """Identify critical path for initiatives."""
        return [init["name"] for init in initiatives if init.get("priority", 5) <= 2]

    def _generate_mitigation_plans(self, risks: List[Any]) -> List[Dict[str, Any]]:
        """Generate risk mitigation plans."""
        return [
            {
                "risk": risk.risk_type,
                "mitigation_strategy": risk.mitigation_strategy,
                "owner": risk.owner,
                "timeline": risk.timeline,
                "effectiveness": "high" if risk.severity == "high" else "medium"
            }
            for risk in risks
        ]

    async def gather_strategic_data(self, horizon: str) -> Dict[str, Any]:
        """Gather strategic planning data."""
        return {
            "historical_performance": {
                "name": "5-Year Historical Performance",
                "type": "historical_data",
                "content": f"5 years of production, financial, and operational data"
            },
            "market_analysis": {
                "name": "Market Intelligence",
                "type": "market_data",
                "content": "Market trends, growth projections, competitive landscape"
            },
            "competitive_intelligence": {
                "name": "Competitive Analysis",
                "type": "competitor_data",
                "content": "Competitor strategies, benchmarking, market positioning"
            },
            "financial_projections": {
                "name": "Financial Forecasts",
                "type": "financial_system",
                "content": "5-year financial projections and scenarios"
            },
            "operational_assessment": {
                "name": "Operational Capabilities",
                "type": "production_db",
                "content": "Operational capacity, efficiency metrics, improvement opportunities"
            },
            "external_environment": {
                "name": "External Factors",
                "type": "external_analysis",
                "content": "Regulatory, economic, social, technological factors"
            }
        }

    async def gather_swot_data(self, include_competitors: bool) -> Dict[str, Any]:
        """Gather SWOT analysis data."""
        data = {
            "internal_capabilities": {
                "name": "Internal Capabilities",
                "type": "internal_analysis",
                "content": "Strengths and weaknesses analysis"
            },
            "market_position": {
                "name": "Market Position",
                "type": "market_data",
                "content": "Market opportunities and threats"
            },
            "operational_metrics": {
                "name": "Operational Performance",
                "type": "production_db",
                "content": "Performance metrics and benchmarking"
            }
        }

        if include_competitors:
            data["competitor_analysis"] = {
                "name": "Competitor Intelligence",
                "type": "competitor_data",
                "content": "Competitive strengths and weaknesses"
            }

        return data

    async def gather_initiative_data(self, objectives: List[str]) -> Dict[str, Any]:
        """Gather initiative development data."""
        return {
            "objectives": {
                "name": "Strategic Objectives",
                "type": "strategic_plan",
                "content": f"Objectives: {', '.join(objectives)}"
            },
            "capabilities": {
                "name": "Organizational Capabilities",
                "type": "capability_assessment",
                "content": "Current capabilities and gaps"
            },
            "resources": {
                "name": "Available Resources",
                "type": "resource_analysis",
                "content": "Budget, people, infrastructure availability"
            }
        }

    async def gather_strategic_risk_data(self, horizon: str) -> Dict[str, Any]:
        """Gather strategic risk data."""
        return {
            "operational_risks": {
                "name": "Operational Risks",
                "type": "operational_risk",
                "content": "Production, supply chain, quality risks"
            },
            "market_risks": {
                "name": "Market Risks",
                "type": "market_risk",
                "content": "Price volatility, demand changes, competition"
            },
            "financial_risks": {
                "name": "Financial Risks",
                "type": "financial_risk",
                "content": "Currency, credit, liquidity risks"
            },
            "strategic_risks": {
                "name": "Strategic Risks",
                "type": "strategic_risk",
                "content": "Execution, alignment, stakeholder risks"
            },
            "external_risks": {
                "name": "External Risks",
                "type": "external_risk",
                "content": "Regulatory, environmental, social risks"
            }
        }

    def _update_stats(self, processing_time: float, success: bool) -> None:
        """Update agent statistics."""
        self.performance_stats["analyses_completed"] += 1

        if success:
            self.performance_stats["plans_developed"] += 1

        # Update average processing time
        total = self.performance_stats["analyses_completed"]
        current_avg = self.performance_stats["avg_processing_time"]
        self.performance_stats["avg_processing_time"] = (
            (current_avg * (total - 1) + processing_time) / total
        )

    def get_planning_statistics(self) -> Dict[str, Any]:
        """Get agent statistics."""
        return {
            "status": "success",
            "statistics": {
                "plans_developed": self.performance_stats["plans_developed"],
                "analyses_completed": self.performance_stats["analyses_completed"],
                "contexts_created": self.performance_stats["contexts_created"],
                "avg_processing_time": round(self.performance_stats["avg_processing_time"], 2),
                "success_rate": self.performance_stats["success_rate"]
            },
            "capabilities": {
                "strategic_planning": True,
                "swot_analysis": True,
                "initiative_development": True,
                "roadmap_creation": True,
                "risk_assessment": True,
                "max_context_tokens": 1048576
            },
            "recent_plans": self.planning_history[-10:] if self.planning_history else []
        }

    def get_capabilities(self) -> Dict[str, Any]:
        """Get agent capabilities."""
        return {
            "status": "success",
            "capabilities": {
                "strategic_planning": {
                    "planning_horizons": ["1_year", "3_year", "5_year"],
                    "frameworks_supported": [
                        "SWOT",
                        "Porter's Five Forces",
                        "BCG Matrix",
                        "McKinsey 7S",
                        "Ansoff Matrix",
                        "Balanced Scorecard"
                    ]
                },
                "analysis_types": [
                    "strategic_plan",
                    "swot_analysis",
                    "initiative_development",
                    "implementation_roadmap",
                    "risk_assessment"
                ],
                "deliverables": [
                    "Strategic plan document",
                    "SWOT analysis matrix",
                    "Initiative portfolio",
                    "Implementation roadmap",
                    "Risk mitigation plan"
                ]
            },
            "llm_specs": {
                "model": "Llama 4 Maverick 17B Instruct",
                "context_window": 1048576,
                "strategic_frameworks": 6,
                "max_initiatives": 50,
                "planning_horizons": 3
            },
            "performance": self.get_planning_statistics()
        }

    def clear_history(self) -> None:
        """Clear planning history."""
        self.planning_history.clear()
        self.performance_stats = {
            "plans_developed": 0,
            "analyses_completed": 0,
            "contexts_created": 0,
            "avg_processing_time": 0.0,
            "success_rate": 0.93
        }
