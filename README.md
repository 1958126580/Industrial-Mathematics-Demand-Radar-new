# 工业数学需求雷达系统 (IMDRS) V2.0

[![构建状态](https://github.com/your-org/imdrs/workflows/CI/badge.svg)](https://github.com/your-org/imdrs/actions)
[![许可证: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![Python 3.11+](https://img.shields.io/badge/python-3.11+-blue.svg)](https://www.python.org/downloads/)
[![TypeScript](https://img.shields.io/badge/TypeScript-5.0+-blue.svg)](https://www.typescriptlang.org/)

## 概述

IMDRS V2.0 是一个人工智能增强的软件系统，用于映射、分析和预测高级数学能力与工业部门需求之间的匹配度。该系统提供：

- **实时需求分析** - 从就业市场、学术出版物和专利中获取数据
- **知识图谱构建** - 链接技能、行业、公司和研究成果
- **预测性预报** - 技能需求趋势预测
- **交互式可视化** - 雷达图和趋势分析
- **个性化推荐** - 职业发展建议

## 系统架构

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                         IMDRS V2.0 系统架构                                   │
├─────────────────────────────────────────────────────────────────────────────┤
│                                                                              │
│  ┌──────────────┐   ┌──────────────┐   ┌──────────────┐   ┌──────────────┐ │
│  │   招聘网站   │   │   学术仓库   │   │   专利数据   │   │   新闻和     │ │
│  │  (LinkedIn,  │   │   (arXiv)    │   │  (USPTO,     │   │   行业趋势   │ │
│  │   Indeed)    │   │              │   │  Espacenet)  │   │              │ │
│  └──────┬───────┘   └──────┬───────┘   └──────┬───────┘   └──────┬───────┘ │
│         │                  │                  │                  │          │
│         └────────────┬─────┴─────────┬────────┴─────────┬────────┘          │
│                      │               │                  │                   │
│                      ▼               ▼                  ▼                   │
│  ┌─────────────────────────────────────────────────────────────────────┐   │
│  │                   数据采集模块 (DIM)                                  │   │
│  │  • 招聘信息爬虫  • 学术论文获取器  • 专利数据导入器                    │   │
│  │  • 新闻聚合器    • 数据标准化处理                                     │   │
│  └─────────────────────────────────────────────────────────────────────┘   │
│                                    │                                        │
│                                    ▼                                        │
│  ┌─────────────────────────────────────────────────────────────────────┐   │
│  │                 知识图谱与自然语言处理引擎 (KGE)                       │   │
│  │  • 技能实体提取器  • 行业分类器  • 关系映射器                          │   │
│  │  • 趋势分析器      • 图数据库 (类Neo4j风格)                           │   │
│  └─────────────────────────────────────────────────────────────────────┘   │
│                                    │                                        │
│                                    ▼                                        │
│  ┌─────────────────────────────────────────────────────────────────────┐   │
│  │                    分析与预测核心 (AC)                                │   │
│  │  • 缺口分数计算器  • 技能预测器  • 推荐引擎                            │   │
│  └─────────────────────────────────────────────────────────────────────┘   │
│                                    │                                        │
│         ┌──────────────────────────┼──────────────────────────┐            │
│         ▼                          ▼                          ▼            │
│  ┌──────────────┐   ┌─────────────────────────┐   ┌──────────────────┐    │
│  │  PostgreSQL  │   │     FastAPI 后端服务     │   │   Elasticsearch  │    │
│  │    + Redis   │   │      (REST API)         │   │   (全文搜索)      │    │
│  └──────────────┘   └───────────┬─────────────┘   └──────────────────┘    │
│                                 │                                          │
│                                 ▼                                          │
│  ┌─────────────────────────────────────────────────────────────────────┐   │
│  │                   React 前端 (仪表盘)                                 │   │
│  │  • 雷达视图  • 详情视图  • 对比工具  • 个性化仪表盘                    │   │
│  └─────────────────────────────────────────────────────────────────────┘   │
│                                                                             │
└─────────────────────────────────────────────────────────────────────────────┘
```

## 快速开始

### 前置条件

- Docker 和 Docker Compose
- Node.js 18+ (本地开发)
- Python 3.11+ (本地开发)
- PostgreSQL 15+
- Redis 7+
- Elasticsearch 8+

### 使用 Docker (推荐)

```bash
# 克隆仓库
git clone https://github.com/your-org/imdrs.git
cd imdrs

# 复制环境配置文件
cp .env.example .env

# 启动所有服务
docker-compose up -d

# 访问应用
# 前端: http://localhost:3000
# API: http://localhost:8000
# API 文档: http://localhost:8000/docs
```

### 本地开发

```bash
# 后端设置
cd server
python -m venv venv
source venv/bin/activate  # Windows系统: venv\Scripts\activate
pip install -r requirements.txt
uvicorn api.main:app --reload

# 前端设置 (新终端)
cd client
npm install
npm run dev
```

## 项目结构

```
imdrs/
├── server/                    # Python FastAPI 后端
│   ├── api/                   # API 层
│   │   ├── routes/            # API 端点
│   │   ├── middleware/        # 认证、跨域、限流
│   │   ├── schemas/           # Pydantic 模型
│   │   └── services/          # 业务逻辑
│   ├── config/                # 配置管理
│   └── tests/                 # 后端测试
├── frontend/                  # React TypeScript 前端
│   ├── src/
│   │   ├── components/        # React 组件
│   │   ├── pages/             # 页面组件
│   │   ├── hooks/             # 自定义 React Hooks
│   │   ├── services/          # API 客户端
│   │   ├── store/             # Redux Toolkit 状态管理
│   │   └── types/             # TypeScript 类型定义
│   └── tests/                 # 前端测试
├── data_pipeline/             # 数据采集与处理
│   ├── connectors/            # 数据源适配器
│   ├── processors/            # 数据转换
│   └── models/                # 数据模型
├── ml_models/                 # 机器学习组件
│   ├── nlp/                   # NLP 模型与提取器
│   ├── forecasting/           # 时间序列预测
│   └── knowledge_graph/       # 知识图谱
├── tests/                     # 测试套件
├── docker/                    # Docker 配置
└── .github/                   # GitHub Actions CI/CD
```

## 功能特性

### 数据采集模块
- 从 LinkedIn、Indeed 和专业网站爬取招聘市场数据
- 从 arXiv、CrossRef 获取学术论文
- 从 USPTO、Espacenet 导入专利数据
- 新闻和行业趋势聚合
- 统一的数据标准化管道

### 知识图谱与自然语言处理引擎
- 数学技能实体提取 (自定义命名实体识别)
- 多标签行业分类
- 关系映射和推理
- 时序趋势分析

### 分析与预测
- 需求-供给缺口分数计算
- 时间序列技能需求预测 (Prophet, LSTM)
- 个性化推荐引擎

### 交互式仪表盘
- 基于 D3.js 的全局雷达视图
- 技能/行业详情视图与趋势图表
- 多实体对比工具
- 带有提醒功能的个性化仪表盘

### 用户管理
- 基于 JWT 的身份认证
- 简历/CV 解析技能提取
- 协作工作区
- 自定义提醒系统

## API 文档

交互式 API 文档可在以下地址访问：
- **Swagger UI**: http://localhost:8000/docs
- **ReDoc**: http://localhost:8000/redoc

## 测试

```bash
# 运行所有后端测试
cd server
pytest --cov=. --cov-report=html

# 运行前端测试
cd frontend
npm run test
npm run test:e2e

# 运行数据管道测试
cd data_pipeline
pytest --cov=. --cov-report=html
```

## 部署

详细的部署说明请参阅 [部署指南](docs/admin/deployment.md)：
- AWS/GCP/Azure 部署
- Kubernetes 配置
- 环境变量管理
- SSL/TLS 设置
- 监控和日志

## 贡献指南

1. Fork 本仓库
2. 创建功能分支 (`git checkout -b feature/amazing-feature`)
3. 提交更改 (`git commit -m '添加精彩功能'`)
4. 推送到分支 (`git push origin feature/amazing-feature`)
5. 提交 Pull Request

## 许可证

本项目采用 MIT 许可证 - 详见 [LICENSE](LICENSE) 文件。

## 致谢

- 数学技能分类基于 AMS 分类体系
- 行业分类与 NAICS 代码对齐
- 使用现代开源技术构建
