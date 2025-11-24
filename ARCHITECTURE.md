# BSP QueryBot AI - Architecture Overview

## System Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                    BSP QueryBot AI System                      │
│              Palm Plantation Intelligence Platform             │
└─────────────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────────────┐
│                          FRONTEND LAYER                        │
│  ┌──────────────┐ ┌──────────────┐ ┌─────────────────────────┐ │
│  │  Query UI    │ │ Voice UI     │ │ Executive Dashboard     │ │
│  └──────────────┘ └──────────────┘ └─────────────────────────┘ │
└─────────────────────────────────────────────────────────────────┘
                           │
                           ▼
┌─────────────────────────────────────────────────────────────────┐
│                    AGENT ORCHESTRATION LAYER                   │
│  ┌───────────────────────────────────────────────────────────┐ │
│  │         Agent Orchestrator & Router                       │ │
│  └───────────────────────────────────────────────────────────┘ │
└─────────────────────────────────────────────────────────────────┘
                           │
                           ▼
┌─────────────────────────────────────────────────────────────────┐
│                      CORE DOMAIN AGENTS                        │
│                                                                 │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────────────┐ │
│  │ TBS Agent    │  │ Budget Agent │  │ Yield Agent          │ │
│  │              │  │              │  │                      │ │
│  │ • Daily Mon. │  │ • Performance│  │ • CPO Yield Opt.     │ │
│  │ • Trends     │  │ • Variance   │  │ • PK Yield Opt.      │ │
│  │ • Alerts     │  │ • Forecasting│  │ • Benchmarks         │ │
│  └──────────────┘  └──────────────┘  └──────────────────────┘ │
│                                                                 │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────────────┐ │
│  │ Supply Chain │  │ Forecasting  │  │ Weather & Irrigation │ │
│  │ Agent        │  │ Agent        │  │ Agent                │ │
│  │              │  │              │  │                      │ │
│  │ • TBS Source │  │ • Production │  │ • Weather Correlation│ │
│  │ • Logistics  │  │ • 30/60/90d  │  │ • Irrigation Opt.   │ │
│  │ • Cost       │  │ • ML Models  │  │ • Alerts            │ │
│  └──────────────┘  └──────────────┘  └──────────────────────┘ │
│                                                                 │
│  ┌──────────────┐                                             │
│  │ Field HR     │                                             │
│  │ Agent        │                                             │
│  │              │                                             │
│  │ • Productivity│                                             │
│  │ • Efficiency │                                             │
│  │ • Workforce  │                                             │
│  └──────────────┘                                             │
└─────────────────────────────────────────────────────────────────┘
                           │
                           ▼
┌─────────────────────────────────────────────────────────────────┐
│                   MULTI-LLM ORCHESTRATOR                       │
│                                                                 │
│  ┌──────────────┐ ┌──────────────┐ ┌─────────────────────────┐ │
│  │ gpt-oss-20b  │ │ Qwen3-32B    │ │ Qwen3-235B (Thinking)  │ │
│  │ (3.6B params)│ │ (32B params) │ │ (235B params)          │ │
│  │ <2s response │ │ Default LLM  │ │ Complex reasoning      │ │
│  │ Ultra-fast   │ │              │ │                        │ │
│  └──────────────┘ └──────────────┘ └─────────────────────────┘ │
│                                                                 │
│  ┌──────────────┐ ┌──────────────┐ ┌─────────────────────────┐ │
│  │  Nemotron    │ │  Llama 4     │ │ Voice & Routing         │ │
│  │ (Multimodal) │ │ (High-Context│ │ Cost Optimizer         │ │
│  │ • Images     │ │  1M tokens)  │ │                         │ │
│  │ • Charts     │ │              │ │                         │ │
│  │ • Documents  │ │              │ │                         │ │
│  └──────────────┘ └──────────────┘ └─────────────────────────┘ │
└─────────────────────────────────────────────────────────────────┘
                           │
                           ▼
┌─────────────────────────────────────────────────────────────────┐
│                    DATA & PROCESSING LAYER                     │
│                                                                 │
│  ┌────────────────┐ ┌────────────────┐ ┌─────────────────────┐ │
│  │ ETL Pipeline   │ │ Streaming Data │ │ Data Quality        │ │
│  │                │ │ Pipeline       │ │ Monitor             │ │
│  │ • CSV Ingest   │ │                │ │                     │ │
│  │ • Validation   │ │ • Kafka        │ │ • Completeness      │ │
│  │ • Transform    │ │ • Flink        │ │ • Accuracy          │ │
│  │ • Load         │ │ • Real-time    │ │ • Anomalies         │ │
│  └────────────────┘ └────────────────┘ └─────────────────────┘ │
└─────────────────────────────────────────────────────────────────┘
                           │
                           ▼
┌─────────────────────────────────────────────────────────────────┐
│                       STORAGE LAYER                            │
│                                                                 │
│  ┌──────────────────────┐ ┌────────────────┐ ┌──────────────┐ │
│  │ PostgreSQL Database  │ │ Vector DB      │ │ Monitoring   │ │
│  │ (Production Data)    │ │ (Qdrant)       │ │ & Logging    │ │
│  │                      │ │               │ │              │ │
│  │ • Plantation Prod.   │ │ • RAG         │ │ • Prometheus │ │
│  │ • Estates            │ │ • Semantic    │ │ • Grafana    │ │
│  │ • Metrics            │ │   Search      │ │ • Logs       │ │
│  │ • Historical Data    │ │ • Knowledge   │ │              │ │
│  └──────────────────────┘ │   Base        │ └──────────────┘ │
│                           └────────────────┘                 │
└─────────────────────────────────────────────────────────────────┘
```

## Core Domain Agents

### 1. TBS Production Monitoring Agent
**Purpose**: Daily TBS monitoring, trend analysis, and performance tracking
- **File**: `src/agents/tbs_production_agent.py`
- **Status**: ✅ OPERATIONAL
- **Capabilities**:
  - Daily TBS summary (own vs third-party vs plasma)
  - Trend analysis (7-day MA, linear regression)
  - Performance alerts (efficiency thresholds)
  - Source optimization recommendations

### 2. Budget vs Actual Analysis Agent
**Purpose**: Budget performance monitoring and variance analysis
- **File**: `src/agents/budget_analysis_agent.py`
- **Status**: ✅ OPERATIONAL (⚠️ data unit issue noted)
- **Capabilities**:
  - Budget achievement tracking (FFB, CPO, PK)
  - Variance analysis and reporting
  - Budget forecasting
  - Performance alerts

### 3. CPO & PK Yield Optimization Agent
**Purpose**: Yield optimization and extraction rate analysis
- **File**: `src/agents/yield_optimization_agent.py`
- **Status**: ✅ OPERATIONAL
- **Capabilities**:
  - CPO & PK yield tracking
  - Extraction rate monitoring
  - Benchmark comparison
  - Optimization scenarios
  - Best practices identification

### 4. Supply Chain Optimization Agent
**Purpose**: TBS sourcing strategy and logistics optimization
- **File**: `src/agents/supply_chain_agent.py`
- **Status**: ✅ OPERATIONAL
- **Capabilities**:
  - Source tracking (home ground, third party, plasma)
  - Cost analysis and estimation
  - Risk assessment
  - Sourcing strategy recommendations

## Technology Stack

### Backend
- **Language**: Python 3.12
- **Framework**: FastAPI (API layer)
- **Database**: PostgreSQL (Docker)
- **ORM**: SQLAlchemy
- **Data Processing**: Pandas, NumPy

### Data Pipeline
- **ETL**: Custom pipeline with validation and transformation
- **Data Source**: CSV files (`final_df.csv`)
- **Records**: 644 production records (Jan 2024 - Oct 2025)

### Multi-LLM Architecture (Planned)
- **gpt-oss-20b** (3.6B params) - Ultra-fast responses (<2s)
- **Qwen3-32B** - Default LLM for general queries
- **Qwen3-235B** - Complex reasoning with thinking mode
- **NVIDIA Nemotron** - Multimodal (images, charts, documents)
- **Llama 4** - High-context (1M tokens) for executive reports
- **Groq API** - Already configured with API key

### Frontend (Planned)
- **Query Interface** - Palm-specific query understanding
- **Voice UI** - Gemini 2.5 Flash integration
- **Mobile Interface** - Field worker interface
- **Executive Dashboard** - Strategic insights and KPIs

## Data Model

### Core Tables
1. **plantation_estates** - Estate master data
2. **plantation_production** - Daily production records
3. **bsp_domain_metrics** - Domain-specific metrics
4. **cross_domain_analytics** - Cross-domain analysis results
5. **domain_knowledge** - Knowledge base for RAG

### Key Metrics
- TBS Efficiency = FFB Process / TBS Receive
- CPO Yield = CPO Produce / FFB Process
- PK Yield = PK Produce / FBF Process
- Budget Achievement = Actual / Budget

## Performance Benchmarks

### Current Performance (October 2025)
- **TBS Efficiency**: 98.40% (Excellent)
- **CPO Yield**: 20.67% (Excellent)
- **PK Yield**: 4.06% (Warning - below 4.5% target)
- **Supply Mix**: 77.4% home ground, 22.6% third party (Optimal)
- **Risk Level**: LOW

## Next Steps

### Phase 1: Complete Core Agents (In Progress)
1. ✅ TBS Production Agent
2. ✅ Budget Analysis Agent
3. ✅ Yield Optimization Agent
4. ✅ Supply Chain Agent
5. ⏳ Production Forecasting Agent
6. ⏳ Weather & Irrigation Agent
7. ⏳ Field HR Productivity Agent

### Phase 2: Multi-LLM Infrastructure
1. ⏳ Multi-LLM Orchestrator
2. ⏳ LLM Clients (gpt-oss-20b, Qwen3, Nemotron, Llama4)
3. ⏳ Cost Optimization Routing
4. ⏳ Voice Processing (Gemini)

### Phase 3: Frontend & Integration
1. ⏳ Agent Orchestration Layer
2. ⏳ Real-time Streaming Pipeline
3. ⏳ Frontend Components
4. ⏳ System Monitoring & Observability

### Phase 4: Deployment
1. ⏳ Edge Deployment
2. ⏳ Offline Capability
3. ⏳ Testing Suite
4. ⏳ Production Deployment

## File Structure

```
query-bot-ai/
├── src/
│   ├── agents/
│   │   ├── tbs_production_agent.py
│   │   ├── budget_analysis_agent.py
│   │   ├── yield_optimization_agent.py
│   │   └── supply_chain_agent.py
│   ├── models.py
│   ├── database.py
│   ├── data_pipeline.py
│   └── config.py
├── demo_all_agents.py
└── requirements.txt
```

## Running the System

### Setup Database
```bash
cd /home/racx/the-project/query-bot-ai
source venv/bin/activate
export PYTHONPATH=/home/racx/the-project/query-bot-ai/src:/home/racx/the-project/query-bot-ai
python setup_db.py
```

### Run Agent Demo
```bash
python demo_all_agents.py
```

## Notes

### Data Quality Issues Identified
1. **Budget Units Mismatch**: Budget values in CSV appear to be in different units than production values (kg). Needs verification with data source.

### Environment Configuration
- **Database**: PostgreSQL (Docker) - Connected ✅
- **API Keys**: Groq API configured in `.env` ✅
- **Python**: 3.12.3 in virtual environment ✅

---

**Last Updated**: November 5, 2025
**Status**: Phase 1 - Core Agents (85% Complete)
