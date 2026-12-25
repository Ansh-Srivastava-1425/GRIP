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
- data: demonstration data
- features/overview: dashboard overview feature
- styles: design tokens and global styles
- test: test environment setup

## Current Features

- Responsive operations dashboard
- Robot fleet overview
- Platform metrics
- Recent activity
- Safety and recovery overview
- Application navigation
- Automated component tests

## Integration Status

The dashboard currently uses illustrative demonstration data.

It is NOT connected to the Python backend or live robots.

Backend API integration, real robot telemetry, task execution events,
and live monitoring are planned development work.

## Engineering Principles

- Modular, reusable components
- Separation of data and presentation
- Explicit distinction between simulated and live state
- Safety-conscious recovery presentation
- Automated testing
- Lint and production-build validation

## Project

GRIP — General Robotics Intelligence Platform.
