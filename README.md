# Industrial Mathematics Demand Radar System (IMDRS) V2.0

[![Build Status](https://github.com/your-org/imdrs/workflows/CI/badge.svg)](https://github.com/your-org/imdrs/actions)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![Python 3.11+](https://img.shields.io/badge/python-3.11+-blue.svg)](https://www.python.org/downloads/)
[![TypeScript](https://img.shields.io/badge/TypeScript-5.0+-blue.svg)](https://www.typescriptlang.org/)

## Overview

IMDRS V2.0 is an AI-enhanced software system for mapping, analyzing, and forecasting the alignment between advanced mathematical competencies and industrial sector demands. The system provides:

- **Real-time demand analysis** from job markets, academic publications, and patents
- **Knowledge graph construction** linking skills, industries, companies, and research
- **Predictive forecasting** of skill demand trajectories
- **Interactive visualizations** with radar charts and trend analysis
- **Personalized recommendations** for career development

## Architecture

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                           IMDRS V2.0 Architecture                            │
├─────────────────────────────────────────────────────────────────────────────┤
│                                                                              │
│  ┌──────────────┐   ┌──────────────┐   ┌──────────────┐   ┌──────────────┐ │
│  │   Job Sites  │   │   Academic   │   │   Patents    │   │    News &    │ │
│  │  (LinkedIn,  │   │   Repos      │   │  (USPTO,     │   │   Industry   │ │
│  │   Indeed)    │   │  (arXiv)     │   │  Espacenet)  │   │    Trends    │ │
│  └──────┬───────┘   └──────┬───────┘   └──────┬───────┘   └──────┬───────┘ │
│         │                  │                  │                  │          │
│         └────────────┬─────┴─────────┬────────┴─────────┬────────┘          │
│                      │               │                  │                   │
│                      ▼               ▼                  ▼                   │
│  ┌─────────────────────────────────────────────────────────────────────┐   │
│  │                   DATA ACQUISITION MODULE (DIM)                      │   │
│  │  • JobMarketScraper  • AcademicFetcher  • PatentsIngester           │   │
│  │  • NewsAggregator    • DataNormalizer                               │   │
│  └─────────────────────────────────────────────────────────────────────┘   │
│                                    │                                        │
│                                    ▼                                        │
│  ┌─────────────────────────────────────────────────────────────────────┐   │
│  │                 KNOWLEDGE GRAPH & NLP ENGINE (KGE)                   │   │
│  │  • SkillEntityExtractor  • IndustryClassifier  • RelationshipMapper │   │
│  │  • TrendAnalyzer         • GraphDatabase (Neo4j-style)              │   │
│  └─────────────────────────────────────────────────────────────────────┘   │
│                                    │                                        │
│                                    ▼                                        │
│  ┌─────────────────────────────────────────────────────────────────────┐   │
│  │              ANALYTICS & FORECASTING CORE (AC)                       │   │
│  │  • GapScoreCalculator  • SkillForecaster  • RecommendationEngine    │   │
│  └─────────────────────────────────────────────────────────────────────┘   │
│                                    │                                        │
│         ┌──────────────────────────┼──────────────────────────┐            │
│         ▼                          ▼                          ▼            │
│  ┌──────────────┐   ┌─────────────────────────┐   ┌──────────────────┐    │
│  │  PostgreSQL  │   │      FastAPI Backend    │   │   Elasticsearch  │    │
│  │    + Redis   │   │      (REST API)         │   │   (Full-Text)    │    │
│  └──────────────┘   └───────────┬─────────────┘   └──────────────────┘    │
│                                 │                                          │
│                                 ▼                                          │
│  ┌─────────────────────────────────────────────────────────────────────┐   │
│  │                   REACT FRONTEND (DASHBOARD)                         │   │
│  │  • RadarView  • DetailView  • ComparisonTool  • PersonalizedDash    │   │
│  └─────────────────────────────────────────────────────────────────────┘   │
│                                                                             │
└─────────────────────────────────────────────────────────────────────────────┘
```

## Quick Start

### Prerequisites

- Docker & Docker Compose
- Node.js 18+ (for local development)
- Python 3.11+ (for local development)
- PostgreSQL 15+
- Redis 7+
- Elasticsearch 8+

### Using Docker (Recommended)

```bash
# Clone the repository
git clone https://github.com/your-org/imdrs.git
cd imdrs

# Copy environment configuration
cp .env.example .env

# Start all services
docker-compose up -d

# Access the application
# Frontend: http://localhost:3000
# API: http://localhost:8000
# API Docs: http://localhost:8000/docs
```

### Local Development

```bash
# Backend setup
cd server
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
pip install -r requirements.txt
uvicorn api.main:app --reload

# Frontend setup (new terminal)
cd client
npm install
npm run dev
```

## Project Structure

```
imdrs/
├── server/                    # Python FastAPI backend
│   ├── api/                   # API layer
│   │   ├── routes/            # API endpoints
│   │   ├── middleware/        # Auth, CORS, rate limiting
│   │   ├── schemas/           # Pydantic models
│   │   └── services/          # Business logic
│   ├── config/                # Configuration management
│   └── tests/                 # Backend tests
├── client/                    # React TypeScript frontend
│   ├── src/
│   │   ├── components/        # React components
│   │   ├── pages/             # Page components
│   │   ├── hooks/             # Custom React hooks
│   │   ├── services/          # API clients
│   │   ├── store/             # Redux Toolkit store
│   │   └── types/             # TypeScript types
│   └── tests/                 # Frontend tests
├── data_pipeline/             # Data ingestion & processing
│   ├── connectors/            # Data source adapters
│   ├── processors/            # Data transformation
│   └── models/                # Data models
├── ml_models/                 # Machine learning components
│   ├── nlp/                   # NLP models & extractors
│   ├── forecasting/           # Time series forecasting
│   └── recommendation/        # Recommendation engine
├── shared/                    # Shared utilities & types
├── docs/                      # Documentation
├── infrastructure/            # Docker, K8s, Terraform
└── scripts/                   # Utility scripts
```

## Features

### Data Acquisition Module
- Job market scraping from LinkedIn, Indeed, and specialist sites
- Academic paper fetching from arXiv, CrossRef
- Patent data ingestion from USPTO, Espacenet
- News and industry trend aggregation
- Unified data normalization pipeline

### Knowledge Graph & NLP Engine
- Mathematical skill entity extraction (custom NER)
- Multi-label industry classification
- Relationship mapping and inference
- Temporal trend analysis

### Analytics & Forecasting
- Demand-Supply Gap Score calculation
- Time-series skill demand forecasting (Prophet, LSTM)
- Personalized recommendation engine

### Interactive Dashboard
- Global Radar View with D3.js visualization
- Skill/Industry detail views with trend charts
- Multi-entity comparison tools
- Personalized dashboards with alerts

### User Management
- JWT-based authentication
- Resume/CV parsing for skill extraction
- Collaborative workspaces
- Custom alert system

## API Documentation

Interactive API documentation is available at:
- **Swagger UI**: http://localhost:8000/docs
- **ReDoc**: http://localhost:8000/redoc

## Testing

```bash
# Run all backend tests
cd server
pytest --cov=. --cov-report=html

# Run frontend tests
cd client
npm run test
npm run test:e2e

# Run data pipeline tests
cd data_pipeline
pytest --cov=. --cov-report=html
```

## Deployment

See [Deployment Guide](docs/admin/deployment.md) for detailed instructions on:
- AWS/GCP/Azure deployment
- Kubernetes configuration
- Environment variable management
- SSL/TLS setup
- Monitoring and logging

## Contributing

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Commit your changes (`git commit -m 'Add amazing feature'`)
4. Push to the branch (`git push origin feature/amazing-feature`)
5. Open a Pull Request

## License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## Acknowledgments

- Mathematical skill taxonomy based on AMS classification
- Industry classification aligned with NAICS codes
- Built with modern open-source technologies
