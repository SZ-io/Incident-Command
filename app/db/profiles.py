"""Queries for the displayed medal, the picture, the frame and uploads. Those that write commit."""

from sqlalchemy import Row, delete, select, update
from sqlalchemy.orm import Session

from .models import Upload, User

UPLOAD = "upload"  # in users.picture: the uploaded picture is in use


def set_medal(session: Session, user_id: int, medal: str | None) -> None:
    session.execute(update(User).where(User.id == user_id).values(medal=medal))
    session.commit()


def set_picture(session: Session, user_id: int, picture: str | None) -> None:
    session.execute(update(User).where(User.id == user_id).values(picture=picture))
    session.commit()


def set_frame(session: Session, user_id: int, frame: str | None) -> None:
    session.execute(update(User).where(User.id == user_id).values(frame=frame))
    session.commit()


def save_upload(
    session: Session, user_id: int, key: str, content_type: str, data: bytes
) -> None:
    """Replace the user's upload, and use it as the picture."""
    # The update comes first: it locks the user's row, so two uploads at once take turns.
    session.execute(update(User).where(User.id == user_id).values(picture=UPLOAD))
    session.execute(delete(Upload).where(Upload.user_id == user_id))
    session.add(Upload(user_id=user_id, key=key, content_type=content_type, data=data))
    session.commit()


def delete_upload(session: Session, user_id: int) -> None:
    """Delete the upload, if there is one. Another picture in use stays."""
    session.execute(
        update(User)
        .where(User.id == user_id, User.picture == UPLOAD)
        .values(picture=None)
    )
    session.execute(delete(Upload).where(Upload.user_id == user_id))
    session.commit()


def upload_key(session: Session, user_id: int) -> str | None:
    """The random part of the upload's address, without its content."""
    return session.scalar(select(Upload.key).where(Upload.user_id == user_id))


def find_upload(session: Session, key: str) -> Row | None:
    """The type and the content. The only query that selects the content."""
    query = select(Upload.content_type, Upload.data).where(Upload.key == key)
    return session.execute(query).one_or_none()
