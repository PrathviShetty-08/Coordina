# GymRevive deployment

This branch packages the GymRevive FastAPI application for Render.

- Source archive: gymrevive-source.tar.xz (excludes local database, caches and secrets).
- Dockerfile: extracts the app, installs Python requirements, applies Alembic migrations and starts Uvicorn using Render's PORT.
- render.yaml: provisions a free Singapore web service and free PostgreSQL database for a temporary demo.

IMPORTANT: Render's free PostgreSQL database expires after 30 days and is not suitable for real gym-member records. Upgrade to persistent paid PostgreSQL and complete the privacy/security checklist before onboarding real customers.
