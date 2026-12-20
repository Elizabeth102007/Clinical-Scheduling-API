import asyncio
import sys
from logging.config import fileConfig

from alembic import context
from dotenv import dotenv_values
from sqlalchemy import pool
from sqlalchemy.engine import Connection, make_url
from sqlalchemy.ext.asyncio import async_engine_from_config
from sqlmodel import SQLModel

from app import models  # noqa: F401  (registers Patient and Appointment)
from app.config import PROJECT_ROOT, get_settings

config = context.config

if config.config_file_name is not None:
    fileConfig(config.config_file_name)

target_metadata = SQLModel.metadata

VALID_TARGETS = ("local", "render")
WRITE_COMMANDS = {"upgrade", "downgrade", "stamp"}


def fail(message: str) -> None:
    sys.exit(f"\nALEMBIC ERROR: {message}\n")


def resolve_database_url() -> tuple[str, str]:
    """Return (target, url). Refuses to run unless a target is chosen."""
    target = context.get_x_argument(as_dictionary=True).get("target")
    if target not in VALID_TARGETS:
        fail(
            "choose a database explicitly:\n"
            "  alembic -x target=local <command>\n"
            "  alembic -x target=render <command>"
        )

    if target == "local":
        url = str(get_settings().DATABASE_URL)
    else:
        url = dotenv_values(PROJECT_ROOT / ".env.render").get("RENDER_DATABASE_URL")
        if not url:
            fail("RENDER_DATABASE_URL not found in .env.render")
        url = url.strip()
        # Render gives postgres:// or postgresql://; the async driver needs +asyncpg
        for prefix in ("postgres://", "postgresql://"):
            if url.startswith(prefix):
                url = "postgresql+asyncpg://" + url[len(prefix):]
        parsed = make_url(url)
        if "ssl" not in parsed.query:  # asyncpg uses `ssl`, not `sslmode`
            parsed = parsed.update_query_dict({"ssl": "require"})
        url = parsed.render_as_string(hide_password=False)

    return target, url


def announce(target: str, url: str) -> None:
    parsed = make_url(url)
    print(
        f"\n>>> ALEMBIC TARGET: {target.upper()} | host={parsed.host}:{parsed.port} "
        f"| database={parsed.database} | user={parsed.username}",
        file=sys.stderr,
    )
    # Extra guard: commands that change the Render database need confirmation
    if target == "render" and WRITE_COMMANDS & set(sys.argv):
        answer = input(
            f"This will CHANGE the RENDER database '{parsed.database}'. "
            "Type the database name to continue: "
        )
        if answer.strip() != parsed.database:
            fail("Confirmation did not match. Nothing was changed.")


target, database_url = resolve_database_url()
announce(target, database_url)

# Escape percent signs for ConfigParser interpolation.
config.set_main_option("sqlalchemy.url", database_url.replace("%", "%%"))


def run_migrations_offline() -> None:
    url = config.get_main_option("sqlalchemy.url")

    context.configure(
        url=url,
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
        compare_type=True,
    )

    with context.begin_transaction():
        context.run_migrations()


def do_run_migrations(connection: Connection) -> None:
    context.configure(
        connection=connection,
        target_metadata=target_metadata,
        compare_type=True,
    )

    with context.begin_transaction():
        context.run_migrations()


async def run_async_migrations() -> None:
    connectable = async_engine_from_config(
        config.get_section(config.config_ini_section, {}),
        prefix="sqlalchemy.",
        poolclass=pool.NullPool,
    )

    async with connectable.connect() as connection:
        await connection.run_sync(do_run_migrations)

    await connectable.dispose()


def run_migrations_online() -> None:
    asyncio.run(run_async_migrations())


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()