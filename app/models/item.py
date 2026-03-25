import json
from datetime import datetime, timezone

from sqlalchemy import DateTime, Float, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base


class Item(Base):
    __tablename__ = "items"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(50), nullable=False)
    postcode: Mapped[str] = mapped_column(String(10), nullable=False)
    latitude: Mapped[float | None] = mapped_column(Float, nullable=True)
    longitude: Mapped[float | None] = mapped_column(Float, nullable=True)
    direction_from_new_york: Mapped[str | None] = mapped_column(String(2), nullable=True)
    title: Mapped[str | None] = mapped_column(String(255), nullable=True)
    users: Mapped[str] = mapped_column(Text, nullable=False, default="[]")
    start_date: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
        default=lambda: datetime.now(timezone.utc),
    )

    def get_users_list(self) -> list[str]:
        return json.loads(self.users) if self.users else []

    def set_users_list(self, users_list: list[str]) -> None:
        self.users = json.dumps(users_list)
