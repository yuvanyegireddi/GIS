from app.db.session import engine
from app.db.base import Base
from app.models import grid_cell, ward  # noqa: F401


def create_all() -> None:
    Base.metadata.create_all(bind=engine)
