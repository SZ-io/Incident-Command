from alembic import context

from app.db import Base, database_url, make_engine

options = {"target_metadata": Base.metadata, "render_as_batch": True}

if context.is_offline_mode():  # `alembic upgrade head --sql`
    context.configure(
        dialect_name=database_url().get_backend_name(), literal_binds=True, **options
    )
    with context.begin_transaction():
        context.run_migrations()
else:
    engine = make_engine(database_url())
    with engine.connect() as connection:
        context.configure(connection=connection, **options)
        with context.begin_transaction():
            context.run_migrations()
    engine.dispose()
