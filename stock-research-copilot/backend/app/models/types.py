from sqlalchemy import JSON
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.sql.type_api import TypeEngine


def json_document_type() -> TypeEngine[object]:
    """Use PostgreSQL JSONB in production and JSON on dialects without JSONB.

    This keeps the application models portable enough for lightweight SQLite
    tests while preserving JSONB semantics for PostgreSQL deployments.
    """

    return JSON().with_variant(JSONB(), "postgresql")
