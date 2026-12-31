# GRIP Dashboard

The web operations interface for GRIP (General Robotics Intelligence Platform).

## Technology

- React 19
- Vite 8
- JavaScript
- CSS
- Lucide React
- ESLint
- Vitest
- React Testing Library
- jsdom

## Setup

Install dependencies:

    npm install

Start the development server:

    npm run dev

## Quality Checks

Run lint:

    npm run lint

Build for production:

    npm run build

Run tests once:

    npm test

Run tests in watch mode:

    npm run test:watch

Preview the production build:

    npm run preview

## Architecture

- components/layout: application layout components
- components/ui: reusable UI elements
- data: demonstration data used by dashboard overview components
- features/overview: dashboard overview feature
- features/task-planner: backend-connected natural-language task planning
- features/execution-monitor: validated simulator task execution and monitoring
- services: backend API client
- styles: design tokens and global styles
- test: test environment setup

## Current Features

- Responsive operations dashboard and application navigation
- Backend-connected system health, application information, capabilities, and task data
- Natural-language task planning through the GRIP API
- Structured task and dependency presentation
- Execution Monitor for stored, validated task plans
- Simulator-only task execution with action and task status updates
- Execution safety notices and interruption handling
- Automated component and integration tests

## Integration Status

The Task Planner and Execution Monitor communicate with the Python FastAPI
backend through the dashboard API client.

Task planning and simulator execution are implemented. Task execution is
restricted to the supported simulator; physical robot execution is disabled.

Some overview content still uses illustrative demonstration data. The
dashboard does not currently provide verified physical robot connectivity,
live robot telemetry, or real-world fleet monitoring.

## Engineering Principles

- Modular, reusable components
- Separation of data and presentation
- Explicit distinction between simulated and live state
- Safety-conscious recovery presentation
- Automated testing
- Lint and production-build validation

## Project

GRIP — General Robotics Intelligence Platform.
