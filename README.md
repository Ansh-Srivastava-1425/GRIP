# GRIP — General Robotics Intelligence Platform

**One Intelligence. Multiple Robots. Infinite Possibilities.**

GRIP is an AI-powered robotics software platform designed to help robotic systems understand human instructions, perceive their surroundings, reason about tasks, plan actions, and execute them safely.

Its long-term vision is to provide a modular, robot-independent intelligence layer that can operate across different robotic platforms and environments.

---

## Project Vision

GRIP aims to develop a shared intelligence platform that can:

- Interpret natural-language instructions.
- Understand environmental context.
- Represent tasks and their dependencies.
- Plan actions using available robot capabilities.
- Validate plans before execution.
- Coordinate task execution.
- Monitor execution and handle interruptions safely.
- Eventually coordinate multiple robotic systems.

The initial development environment is a simulated smart home, with the architecture designed to support broader robotics applications.

## Current Development Status

**Development branch:** `dev`

**Current release candidate:** GRIP v0.5.0 — Robot-Aware Task Execution.

**Previous release:** GRIP v0.4.0 — Robot Integration Foundation.

**Next development milestone:** To be defined after v0.5.0.

The completed v0.3.0 implementation includes:

- Natural-language task interpretation through an Ollama-backed LLM.
- Structured task and dependency graph generation.
- Capability and action-schema validation.
- Task planning, orchestration and execution-state management.
- Interrupted-execution handling and state reconciliation foundations.
- Conservative recovery policies.
- A FastAPI backend with task creation, inspection and simulator execution endpoints.
- A React dashboard with connected Task Planner and Execution Monitor features.

The v0.4.0 Robot Integration Foundation introduced robot descriptors and lifecycle models, a thread-safe robot registry, per-robot capability discovery, a common robot-adapter contract, simulator adapters, and a standalone multi-robot simulator. The dashboard includes a read-only Robot Fleet view backed by `GET /api/v1/robots`.

The v0.5.0 Robot-Aware Task Execution milestone connects this foundation to task orchestration. Tasks are planned independently of robot selection; users explicitly assign each action to a registered, available robot that declares the required capability. Assignment batches are validated atomically. Before execution, GRIP preflights every assignment so incomplete or invalid assignments are rejected before any action starts. Valid actions are dispatched through the multi-robot simulator, and action responses retain the assigned robot and simulator result message.

Execution remains sequential and respects task dependencies. Different robot assignments do not enable parallel task execution in this release. There is no automatic robot assignment, robot registration API, lifecycle-management API, physical robot control, ROS 2 integration, or verified hardware connectivity. An empty robot registry does not imply that robots are available; robots must be explicitly registered and made available by a trusted integration.

## Architecture Overview

GRIP follows a modular architecture:

| Layer | Responsibility |
|---|---|
| AI | LLM client and natural-language task interpretation |
| Core | Task models, planning, validation, orchestration and recovery |
| Application | Runtime management, task service and repository |
| API | HTTP endpoints, request handling and response serialization |
| Simulation | Simulated robot action execution |
| Robotics | Robot identity, adapter contracts and registry foundation |
| Integrations | Adapter implementations, currently limited to the simulator |
| Dashboard | Task planning, execution monitoring and application-state visibility |

The platform does not currently provide verified physical robot connectivity or live robot telemetry.

## Technology Stack

### Backend
- Python
- FastAPI
- Pydantic
- Uvicorn
- Pytest

### Frontend
- React
- JavaScript
- Vite
- Vitest
- React Testing Library
- ESLint

### AI Integration
- Ollama
- LLM-based natural-language task interpretation

### Planned Robotics and Device Integrations
- C++
- ROS 2
- Gazebo
- OpenCV
- Advanced perception and machine learning
- Navigation and motion planning
- MQTT and smart-device integrations

## Repository Structure

```text
GRIP/
├── dashboard/               # React operations dashboard
│   └── src/
│       ├── app/
│       ├── components/
│       ├── data/
│       ├── features/
│       ├── services/
│       ├── styles/
│       └── test/
├── docs/
│   ├── architecture/        # Architecture and API documentation
│   └── decisions/           # Architecture decisions
├── src/
│   ├── ai/
│   ├── api/                 # FastAPI application and schemas
│   ├── application/         # Runtime and application services
│   ├── core/                # Core robotics intelligence
│   ├── integrations/
│   ├── perception/
│   ├── robotics/
│   └── simulation/
├── tests/
│   ├── integration/
│   └── unit/
├── requirements.txt
├── README.md
└── .gitignore
```

## Getting Started

### 1. Clone the repository

```bash
git clone https://github.com/Ansh-Srivastava-1425/GRIP.git
cd GRIP
```

### 2. Set up the Python environment

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```

### 3. Configure Ollama

Install Ollama, start its service, and download the model:

```bash
ollama pull qwen2.5:7b
```

GRIP reads `GRIP_ENVIRONMENT`, `GRIP_OLLAMA_BASE_URL`, `GRIP_OLLAMA_MODEL`, and `GRIP_OLLAMA_TIMEOUT` from the process environment. GRIP does not automatically load `.env` files.

Load the example configuration from the repository root before starting the backend:

```bash
set -a
source .env.example
set +a
```

You can copy `.env.example` to `.env`, edit the values, and source `.env` instead.

### 4. Start the backend API

```bash
.venv/bin/python -m uvicorn src.api.app:create_app \
  --factory \
  --host 127.0.0.1 \
  --port 8000
```

The backend will be available at:

`http://127.0.0.1:8000`

API documentation is available through FastAPI's generated OpenAPI interface when the application is running.

### 5. Start the dashboard

Open another terminal:

```bash
cd dashboard
npm ci
npm run dev
```

The Vite development server will display the local dashboard URL in the terminal.

The dashboard expects the backend API to be available through its configured development proxy.

## Testing

### Backend tests

From the repository root:

```bash
PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 .venv/bin/python -m pytest -q
```

### Frontend tests

From the dashboard directory:

```bash
npm test -- --run
```

### Frontend linting

```bash
npm run lint
```

### Production build

```bash
npm run build
```

## Development Philosophy

GRIP is developed with an emphasis on:

1. Modular and maintainable architecture.
2. Robot-independent interfaces wherever practical.
3. Structured task planning rather than uncontrolled AI-generated actions.
4. Independent safety validation before execution.
5. Closed-loop execution and feedback.
6. Reproducible testing and simulation.
7. Clear documentation and measurable progress.
8. Disciplined version control and engineering practices.

AI-generated plans must never bypass safety validation or robot-control constraints.

## Safety Principles

- Invalid task plans must not proceed to execution.
- Interrupted execution must be distinguished from ordinary failure.
- Unknown physical outcomes must remain explicitly unknown.
- Recovery recommendations must not automatically become execution commands.
- Human approval requirements must not be bypassed.
- Simulated robot activity must not be represented as verified physical connectivity.

## Planned Development

Future development may include:

- Persistent task storage.
- Authentication and authorization.
- Robot adapters and verified physical connectivity.
- Perception and world modelling.
- Event streaming and live operational monitoring.
- Multi-robot coordination.

These capabilities will be introduced incrementally with explicit architectural and safety requirements.

---

**GRIP — General Robotics Intelligence Platform**

Building toward reliable, extensible and safe robotic intelligence.