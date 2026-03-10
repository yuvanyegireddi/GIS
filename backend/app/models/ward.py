from sqlalchemy import Integer, String
from sqlalchemy.orm import Mapped, mapped_column, relationship
from geoalchemy2 import Geometry

from app.db.base import Base


class Ward(Base):
    __tablename__ = "wards"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(128), unique=True, nullable=False)
    zone: Mapped[str] = mapped_column(String(64), nullable=False)
    population: Mapped[int] = mapped_column(Integer, nullable=False, default=0)

    geom = mapped_column(Geometry(geometry_type="MULTIPOLYGON", srid=4326), nullable=False)

    cells = relationship("GridCell", back_populates="ward", cascade="all,delete-orphan")
