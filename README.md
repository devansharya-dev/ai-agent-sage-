# SAGE — Autonomous Developer Intelligence Platform

\<p align="center">   \<strong>A Local-First AI Agent for Intelligent Software Engineering\</strong>   \<br/>   Building towards controlled autonomous coding, codebase intelligence, and agent-driven development. \</p>

\<p align="center">   \<img src="[https://img.shields.io/badge/Python-3.10+-blue?logo=python&logoColor=white](https://img.shields.io/badge/Python-3.10+-blue?logo=python\&logoColor=white)" />   \<img src="[https://img.shields.io/badge/LLM-Ollama-black?logo=ollama](https://img.shields.io/badge/LLM-Ollama-black?logo=ollama)" />   \<img src="[https://img.shields.io/badge/Model-Qwen%202.5%20Coder-orange](https://img.shields.io/badge/Model-Qwen%202.5%20Coder-orange)" />   \<img src="[https://img.shields.io/badge/Status-Active%20Development-green](https://img.shields.io/badge/Status-Active%20Development-green)" />   \<img src="[https://img.shields.io/badge/License-TBD-lightgrey](https://img.shields.io/badge/License-TBD-lightgrey)" /> \</p>

---

## Overview

**SAGE** is a local-first Autonomous Developer Intelligence Platform designed to understand codebases, reason about software engineering tasks, and execute development tools under controlled human supervision.

Unlike a traditional chatbot, SAGE is being built around an agentic architecture where an AI agent can:

- Understand project structures and source code.
- Analyze dependencies and locate code symbols.
- Make decisions based on previous execution results.
- Select and execute registered development tools.
- Manage task state and execution history.
- Enforce tool permissions and human approval.
- Progress towards autonomous software development.

The long-term vision is to build an AI software engineering system that can research, plan, code, debug, test, and improve software projects.

> **Current Stage:** Core Agent Architecture, Codebase Intelligence, and Controlled Tool Execution.

## Architecture

SAGE uses a modular architecture with an Orchestrator coordinating the agent's execution loop.

```text
                 USER OBJECTIVE
                       |
                       v
                 ORCHESTRATOR
                       |
                       v
                DECISION ENGINE
                       |
                       v
                 TOOL REGISTRY
                       |
                       v
                PERMISSION CHECK
                       |
                       v
                HUMAN APPROVAL
                       |
                       v
                 TOOL EXECUTION
                       |
                       v
                   AGENT STATE
                       |
                       v
                DECISION ENGINE
                       |
                 NEXT ACTION
                       |
                       v
                     FINISH
```

### Core Components

| Component             | Responsibility                                   |
| --------------------- | ------------------------------------------------ |
| Orchestrator          | Coordinates the agent execution loop             |
| Decision Engine       | Selects the next action using the LLM            |
| Tool Registry         | Registers tools and validates their arguments    |
| Agent State           | Maintains task context and execution history     |
| Approval Manager      | Requests human approval for sensitive operations |
| Codebase Intelligence | Scans, parses, and searches source code          |
| LLM Client            | Communicates with locally running Ollama models  |

## Tech Stack

| Technology        | Purpose                                     |
| ----------------- | ------------------------------------------- |
| Python            | Core application                            |
| Ollama            | Local LLM inference                         |
| Qwen 2.5 Coder 7B | Primary language model                      |
| Nomic Embed Text  | Embeddings for planned memory and retrieval |
| Python AST        | Source-code analysis                        |
| pathlib           | Filesystem operations                       |
| inspect           | Dynamic tool parameter discovery            |

## Features

### Agent Intelligence

- LLM-powered decision-making.
- Dynamic tool selection.
- Multi-step execution loop.
- Previous decision and tool-result awareness.
- Duplicate action prevention.
- Iteration limits and execution tracking.

### Codebase Intelligence

- Project structure scanning.
- Programming language detection.
- Python AST parsing.
- Import and dependency classification.
- Text-based code search.
- Function and class symbol discovery.

### Tool Management

- Dynamic tool registration.
- Automatic parameter discovery.
- Tool argument validation.
- Centralized execution.

### Security and Control

- Read, write, and execute permission levels.
- Permission validation before tool execution.
- Human approval and rejection workflow.
- Unauthorized operations are blocked.
- Execution history and failure tracking.

## Getting Started

### Prerequisites

- Python 3.10 or higher.
- [Ollama](https://ollama.com/download).
- Qwen 2.5 Coder 7B model.

### Installation

**1. Clone the repository**

```bash
git clone <repository-url>
cd ai-agent
```

**2. Install dependencies**

```bash
pip install -r requirements.txt
```

**3. Download the models**

```bash
ollama pull qwen2.5-coder:7b
ollama pull nomic-embed-text
```

**4. Start Ollama**

```bash
ollama serve
```

**5. Configure Python path**

PowerShell:

```powershell
$env:PYTHONPATH = "src"
```

**6. Run component tests**

```powershell
python scripts/test_permissions.py
python scripts/test_approval.py
python scripts/test_approval_integration.py
python scripts/test_orchestrator_approval.py
```

## Project Structure

```text
ai-agent/
├── src/
│   └── sage/
│       ├── core/
│       │   ├── orchestrator.py
│       │   ├── planner.py
│       │   ├── state.py
│       │   ├── decision_engine.py
│       │   └── approval.py
│       │
│       ├── agents/
│       ├── llm/
│       ├── tools/
│       ├── codebase/
│       ├── sandbox/
│       ├── memory/
│       ├── learning/
│       ├── evaluation/
│       └── api/
│
├── data/
├── tests/
├── scripts/
├── docs/
├── requirements.txt
└── README.md
```

*Some directories are reserved for planned components.*

## Development Roadmap

### Phase 1 — Core Agent Architecture

- [x] Ollama integration
- [x] Agent State Management
- [x] Tool Registry
- [x] Decision Engine
- [x] Dynamic Orchestrator
- [x] Duplicate action prevention
- [x] Codebase Scanner and Parser
- [x] Dependency Analyzer
- [x] Code Search
- [x] Tool Permission System
- [x] Human Approval Integration

### Phase 2 — Autonomous Software Engineering

- [ ] Complete LLM-to-tool approval workflow testing
- [ ] File creation and modification tools
- [ ] Code modification and patch generation
- [ ] Isolated execution sandbox
- [ ] Controlled terminal execution
- [ ] Automated testing and validation

### Phase 3 — Memory and Learning

- [ ] Short-term memory
- [ ] Long-term memory
- [ ] Vector storage and retrieval
- [ ] Knowledge acquisition
- [ ] Feedback management
- [ ] Self-evaluation

### Phase 4 — Advanced Agent Intelligence

- [ ] Research Agent
- [ ] Developer Agent
- [ ] Evaluator Agent
- [ ] Multi-agent collaboration
- [ ] Improved planning and reasoning

### Phase 5 — Platform Development

- [ ] API layer
- [ ] Developer interface
- [ ] Task monitoring
- [ ] Execution history
- [ ] Project management interface

## Security Philosophy

SAGE is being developed with controlled autonomy as a core principle.

Sensitive operations should not execute simply because an LLM requests them.

The system uses:

- Permission checks to control tool access.
- Human approval for sensitive operations.
- Execution tracking for traceability.
- A planned isolated sandbox for safer code execution.

**Note:** Current filesystem protections are not a complete OS-level security boundary. SAGE is an experimental development project and is not production-ready.

## Project Vision

The ultimate goal is to move beyond AI-assisted coding towards **controlled autonomous software engineering**.

SAGE aims to become an agent capable of understanding a software project, planning solutions, implementing changes, validating results, and learning from feedback — while keeping humans in control of critical operations.

---

\<p align="center">
&#x20; \<strong>SAGE\</strong>
&#x20; \<br/>
&#x20; From AI Assistance to Controlled Autonomous Software Engineering.
\</p>

\<p align="center">
&#x20; Built with Python, Ollama, and a focus on understanding how intelligent agents actually work.
\</p>
