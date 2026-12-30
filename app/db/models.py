"""Tables for the accounts, runs, profile and store specs."""

from datetime import UTC, datetime
from uuid import UUID

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    LargeBinary,
    MetaData,
    String,
    TypeDecorator,
    func,
)
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


class UtcDateTime(TypeDecorator):
    """Aware datetimes only, stored and read back as UTC (SQLite drops the zone)."""

    impl = DateTime(timezone=True)
    cache_ok = True

    def process_bind_param(self, value: datetime | None, dialect):
        if value is None:
            return None
        if value.tzinfo is None:
            raise ValueError("datetime must have a timezone")
        return value.astimezone(UTC)

    def process_result_value(self, value: datetime | None, dialect):
        if value is None:
            return None
        if value.tzinfo is None:
            return value.replace(tzinfo=UTC)
        return value.astimezone(UTC)


class Base(DeclarativeBase):
    metadata = MetaData(
        naming_convention={
            "ix": "ix_%(table_name)s_%(column_0_N_name)s",
            "ck": "ck_%(table_name)s_%(constraint_name)s",
            "fk": "fk_%(table_name)s_%(column_0_N_name)s_%(referred_table_name)s",
            "pk": "pk_%(table_name)s",
        }
    )


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(primary_key=True)
    username: Mapped[str] = mapped_column(String(20))  # as typed at registration
    password_hash: Mapped[str] = mapped_column(String(255))
    # IDs from the lists in code: a new medal, picture or frame needs no migration.
    medal: Mapped[str | None] = mapped_column(String(32))  # the displayed one
    picture: Mapped[str | None] = mapped_column(String(32))  # "upload": see Upload
    frame: Mapped[str | None] = mapped_column(String(32))

    runs: Mapped[list["Run"]] = relationship(back_populates="user")


# Usernames are not case-sensitive: `Dana` and `dana` are the same user.
Index("uq_users_username_lower", func.lower(User.username), unique=True)


class Token(Base):
    """A login. Only the token's SHA-256 is stored, so the table cannot be used to log in."""

    __tablename__ = "tokens"

    token_hash: Mapped[str] = mapped_column(String(64), primary_key=True)
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), index=True
    )
    expires_at: Mapped[datetime] = mapped_column(UtcDateTime)


class Upload(Base):
    """The uploaded picture of a user. No relationship from User, so that no query
    loads the content by accident.
    """

    __tablename__ = "uploads"
    __table_args__ = (
        CheckConstraint(
            "content_type IN ('image/png', 'image/jpeg', 'image/webp')",
            name="content_type",
        ),
    )

    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), primary_key=True
    )
    key: Mapped[str] = mapped_column(String(22), unique=True, index=True)  # its address
    content_type: Mapped[str] = mapped_column(String(10))
    data: Mapped[bytes] = mapped_column(LargeBinary)


class Purchase(Base):
    """An item that a user bought in the store. The balance is worked out from these and
    from the runs, and never stored.
    """

    __tablename__ = "purchases"
    __table_args__ = (CheckConstraint("price > 0", name="price"),)

    # Together the primary key, so an item is bought once.
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), primary_key=True
    )
    item: Mapped[str] = mapped_column(String(32), primary_key=True)
    price: Mapped[int]  # what was paid: a later price changes no old balance
    bought_at: Mapped[datetime] = mapped_column(UtcDateTime)


class Run(Base):
    """A finished run. Runs in progress are not stored here."""

    __tablename__ = "runs"
    __table_args__ = (
        CheckConstraint("length(path) = 3", name="path"),
        CheckConstraint("uptime BETWEEN 0 AND 100", name="uptime"),
        CheckConstraint("exposure BETWEEN 0 AND 100", name="exposure"),
        CheckConstraint("evidence BETWEEN 0 AND 100", name="evidence"),
        CheckConstraint("speed BETWEEN 0 AND 100", name="speed"),
        CheckConstraint("score BETWEEN 0 AND 100", name="score"),
        CheckConstraint("rank IN ('S', 'A', 'B', 'C')", name="rank"),
        CheckConstraint("mode IN ('live', 'offline')", name="mode"),
        CheckConstraint("(mode = 'offline') = (story_id IS NOT NULL)", name="story_id"),
    )

    # Given to the run when it starts, so saving the same run twice is rejected.
    id: Mapped[UUID] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    path: Mapped[str] = mapped_column(String(3))  # the three choices, e.g. "ACB"
    uptime: Mapped[int]
    exposure: Mapped[int]
    evidence: Mapped[int]
    speed: Mapped[int]
    score: Mapped[int]
    rank: Mapped[str] = mapped_column(String(1))
    mode: Mapped[str] = mapped_column(String(7))
    # NULL only for a live run. No foreign key: stories are files.
    story_id: Mapped[str | None] = mapped_column(String(64))
    finished_at: Mapped[datetime] = mapped_column(UtcDateTime)

    user: Mapped[User] = relationship(back_populates="runs")
