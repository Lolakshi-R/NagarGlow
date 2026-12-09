from functools import wraps
from flask import abort
from flask_login import current_user, login_required


def role_required(*roles):
    """Ensure the authenticated user holds one of the allowed roles."""

    def decorator(view_func):
        @wraps(view_func)
        @login_required
        def wrapped(*args, **kwargs):
            if current_user.role not in roles:
                abort(403)
            return view_func(*args, **kwargs)

        return wrapped

    return decorator


def citizen_required(view_func):
    return role_required("citizen")(view_func)


def admin_required(view_func):
    return role_required("admin")(view_func)


def worker_required(view_func):
    return role_required("worker")(view_func)
