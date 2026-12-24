from flask import Blueprint

bp = Blueprint("envios", __name__)

from . import routes  # noqa: E402,F401
