"""ZONE 4: Service layer for Tabiy ID Olympus Engine v9.0.

Exposes the soft-voting decision engine that aggregates the four AI component
verdicts into a final authentication decision.
"""

from app.services.decision_engine import decision_engine

__all__ = ["decision_engine"]
