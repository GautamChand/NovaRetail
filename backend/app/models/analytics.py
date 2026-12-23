"""
NovaRetail — Analytics, Recommendations & AI History Models
"""

from datetime import datetime

from sqlalchemy import Column, Integer, String, DateTime, ForeignKey, Text, JSON, Index
from sqlalchemy.orm import relationship

from app.database.base import Base


class InventoryRecommendation(Base):
    """System-generated actionable inventory recommendation."""
    __tablename__ = "inventory_recommendations"

    id = Column(Integer, primary_key=True, index=True)
    product_id = Column(Integer, ForeignKey("products.id"), nullable=False)
    warehouse_id = Column(Integer, ForeignKey("warehouses.id"), nullable=True)
    recommendation_type = Column(String(30), nullable=False)
    priority = Column(String(20), nullable=False)
    current_stock = Column(Integer, nullable=True)
    recommended_action = Column(String(255), nullable=False)
    recommended_quantity = Column(Integer, nullable=True)
    explanation = Column(Text, nullable=False)
    status = Column(String(20), default="active", nullable=False)
    generated_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    resolved_at = Column(DateTime, nullable=True)

    product = relationship("Product", back_populates="inventory_recommendations")

    __table_args__ = (
        Index("ix_recommendations_status_type", "status", "recommendation_type"),
        Index("ix_recommendations_product", "product_id"),
    )

    def __repr__(self) -> str:
        return f"<Recommendation(type='{self.recommendation_type}', product={self.product_id})>"


class AnalyticsSnapshot(Base):
    """Pre-computed analytics JSON snapshots for fast dashboard loading."""
    __tablename__ = "analytics_snapshots"

    id = Column(Integer, primary_key=True, index=True)
    snapshot_type = Column(String(100), nullable=False, index=True)
    snapshot_date = Column(DateTime, nullable=False)
    data = Column(JSON, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    __table_args__ = (
        Index("ix_snapshots_type_date", "snapshot_type", "snapshot_date"),
    )

    def __repr__(self) -> str:
        return f"<AnalyticsSnapshot(type='{self.snapshot_type}', date={self.snapshot_date})>"


class AIAnalysisHistory(Base):
    """Audit trail for AI analytics assistant queries."""
    __tablename__ = "ai_analysis_history"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    question = Column(Text, nullable=False)
    structured_intent = Column(JSON, nullable=True)
    analytics_results = Column(JSON, nullable=True)
    ai_response = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    user = relationship("User", back_populates="ai_analysis_history")

    __table_args__ = (
        Index("ix_ai_history_user_time", "user_id", "created_at"),
    )

    def __repr__(self) -> str:
        return f"<AIAnalysisHistory(user={self.user_id})>"
