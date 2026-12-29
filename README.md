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

**Current milestone:** GRIP v0.2 — Backend Integration and Operations Dashboard.

The current implementation includes:

- Structured task and dependency graph models.
- Rule-based task interpretation.
- Task planning and orchestration foundations.
- Execution-state management.
- Interrupted-execution handling.
- Robot-state reconciliation interfaces.
- Conservative recovery policies.
- A FastAPI backend with versioned, read-only endpoints.
- A React-based operations dashboard connected to the backend.

The initial API exposes application health, system information, registered capabilities, and task information.

**Important:** GRIP does not currently provide verified physical robot connectivity, live robot telemetry, or dashboard-based robot control.

## Architecture Overview

GRIP follows a modular architecture:

| Layer | Responsibility |
|---|---|
| Core | Task models, planning, validation, orchestration and recovery |
| Application | Runtime management and task repository |
| API | HTTP endpoints, request handling and response serialization |
| Dashboard | Operations interface and application-state visibility |
| AI | Natural-language and future LLM integrations |
| Robotics and Simulation | Future robot adapters and simulated execution |

The backend API is currently read-only. Robot execution and safety-sensitive operations are not exposed through dashboard endpoints.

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

### Planned Robotics and AI Technologies
- C++
- ROS 2
- Gazebo
- OpenCV
- Machine learning and AI models
- Large Language Models
- Navigation and motion planning
- MQTT and smart-device integrations

## Repository Structure

```text
GRIP/
├── config/                  # Application configuration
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
├── examples/                # Project examples
├── scripts/                 # Development scripts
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

### 3. Start the backend API

```bash
.venv/bin/python -m uvicorn src.api.app:create_app \
  --factory \
  --host 127.0.0.1 \
  --port 8000
```

The backend will be available at:

`http://127.0.0.1:8000`

API documentation is available through FastAPI's generated OpenAPI interface when the application is running.

### 4. Start the dashboard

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
- Robotics simulation integration.
- Perception and world modelling.
- AI-assisted task interpretation and planning.
- Event streaming and live operational monitoring.
- Multi-robot coordination.

These capabilities will be introduced incrementally with explicit architectural and safety requirements.

---

**GRIP — General Robotics Intelligence Platform**

Building toward reliable, extensible and safe robotic intelligence.