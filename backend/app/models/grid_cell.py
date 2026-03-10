from sqlalchemy import Float, ForeignKey, Integer
from sqlalchemy.orm import Mapped, mapped_column, relationship
from geoalchemy2 import Geometry

from app.db.base import Base


class GridCell(Base):
    __tablename__ = "grid_cells"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    ward_id: Mapped[int] = mapped_column(ForeignKey("wards.id"), index=True)

    elevation_m: Mapped[float] = mapped_column(Float, nullable=False)
    slope_pct: Mapped[float] = mapped_column(Float, nullable=False)
    flow_direction_deg: Mapped[float] = mapped_column(Float, nullable=False)

    runoff_coefficient: Mapped[float] = mapped_column(Float, nullable=False)
    drain_capacity_m3: Mapped[float] = mapped_column(Float, nullable=False)
    rainfall_intensity_mm: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    river_proximity_m: Mapped[float] = mapped_column(Float, nullable=False)
    historical_flood_weight: Mapped[float] = mapped_column(Float, nullable=False, default=0.5)

    area_m2: Mapped[float] = mapped_column(Float, nullable=False, default=2500.0)
    geom = mapped_column(Geometry(geometry_type="POLYGON", srid=4326), nullable=False)

    ward = relationship("Ward", back_populates="cells")
