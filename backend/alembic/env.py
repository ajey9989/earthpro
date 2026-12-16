from alembic import context
from geoalchemy2 import alembic_helpers
from sqlalchemy import create_engine

from app import models  # noqa: F401 - register tables
from app.config import get_settings
from app.db import Base

# Migrations use Neon's direct endpoint rather than the transaction pooler.
url = get_settings().database_url.replace("-pooler.", ".")
engine = create_engine(url)
with engine.connect() as connection:
    # The postgis Docker image adds "tiger" schemas to search_path; restrict to public so
    # autogenerate never sees (or tries to drop) extension tables.
    connection.exec_driver_sql("SET search_path TO public")
    connection.commit()
    context.configure(
        connection=connection, target_metadata=Base.metadata,
        include_object=alembic_helpers.include_object,
        process_revision_directives=alembic_helpers.writer,
        render_item=alembic_helpers.render_item)
    with context.begin_transaction():
        context.run_migrations()
