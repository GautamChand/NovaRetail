"""
NovaRetail — Forecast & Model Registry Models
"""

from datetime import datetime

from sqlalchemy import (
    Column, Integer, String, Boolean, DateTime, Date, ForeignKey,
    Numeric, JSON, Index,
)
from sqlalchemy.orm import relationship

from app.database.base import Base


class DemandForecast(Base):
    """Stored demand forecast for a product (optionally per warehouse)."""
    __tablename__ = "demand_forecasts"

    id = Column(Integer, primary_key=True, index=True)
    product_id = Column(Integer, ForeignKey("products.id"), nullable=False)
    warehouse_id = Column(Integer, ForeignKey("warehouses.id"), nullable=True)
    forecast_date = Column(Date, nullable=False)
    period_start = Column(Date, nullable=False)
    period_end = Column(Date, nullable=False)
    predicted_demand = Column(Numeric(12, 2), nullable=False)
    confidence_lower = Column(Numeric(12, 2), nullable=True)
    confidence_upper = Column(Numeric(12, 2), nullable=True)
    model_name = Column(String(100), nullable=False)
    model_version = Column(String(50), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    product = relationship("Product", back_populates="demand_forecasts")

    __table_args__ = (
        Index("ix_forecasts_product_period", "product_id", "period_start", "period_end"),
    )

    def __repr__(self) -> str:
        return f"<DemandForecast(product={self.product_id}, demand={self.predicted_demand})>"


class ForecastModel(Base):
    """Model registry tracking trained forecasting models and evaluation metrics."""
    __tablename__ = "forecast_models"

    id = Column(Integer, primary_key=True, index=True)
    model_name = Column(String(100), nullable=False)
    version = Column(String(50), nullable=False)
    product_id = Column(Integer, ForeignKey("products.id"), nullable=True)
    training_date = Column(Date, nullable=False)
    mae = Column(Numeric(12, 4), nullable=True)
    rmse = Column(Numeric(12, 4), nullable=True)
    mape = Column(Numeric(8, 4), nullable=True)
    parameters = Column(JSON, nullable=True)
    is_active = Column(Boolean, default=True, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    product = relationship("Product", back_populates="forecast_models")

    def __repr__(self) -> str:
        return f"<ForecastModel(name='{self.model_name}', v={self.version}, mae={self.mae})>"
