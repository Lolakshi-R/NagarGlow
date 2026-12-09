from typing import List, Optional
from database import db
from database.models import Notification, User


def create_notification(
    user_id: int,
    title: str,
    message: str,
    complaint_id: Optional[int] = None,
    commit: bool = False,
) -> Notification:
    note = Notification(
        user_id=user_id,
        complaint_id=complaint_id,
        title=title,
        message=message,
    )
    db.session.add(note)
    if commit:
        db.session.commit()
    return note


def notify_admins(
    title: str,
    message: str,
    complaint_id: Optional[int] = None,
    commit: bool = False,
) -> None:
    admins = User.query.filter_by(role="admin", is_active_account=True).all()
    for admin in admins:
        create_notification(
            user_id=admin.id,
            title=title,
            message=message,
            complaint_id=complaint_id,
            commit=False,
        )
    if commit:
        db.session.commit()


def get_user_notifications(user_id: int, limit: int = 20) -> List[Notification]:
    return (
        Notification.query.filter_by(user_id=user_id)
        .order_by(Notification.created_at.desc())
        .limit(limit)
        .all()
    )


def get_unread_count(user_id: int) -> int:
    return Notification.query.filter_by(user_id=user_id, is_read=False).count()


def mark_notification_read(notification_id: int, user_id: int) -> bool:
    note = Notification.query.filter_by(id=notification_id, user_id=user_id).first()
    if not note:
        return False
    note.is_read = True
    db.session.commit()
    return True


def mark_all_notifications_read(user_id: int) -> int:
    updated = Notification.query.filter_by(user_id=user_id, is_read=False).update(
        {"is_read": True}
    )
    db.session.commit()
    return updated
