# Project Overview

## Problem
Urban commuters and traffic engineers lack an accessible, transparent tool that links geospatial road inspection with leak-free congestion forecasting and what-if simulation.

## Goals & Scope
- Deliver a modular traffic intelligence platform with 5 core modules + Scenario Simulator.
- Enforce strict chronological validation and transparent congestion thresholds.
- Support both local SQLite and production PostgreSQL via SQLAlchemy.

## MVP Boundaries
- Offline-first: works without paid APIs using a reproducible synthetic Chennai network (`seed=42`) or user-uploaded CSVs.
- Clearly distinguishes synthetic/historical data from live telemetry.
