from piccolo.apps.migrations.auto.migration_manager import MigrationManager
from piccolo.table import Table


# Dummy table we use to execute raw SQL with
class RawTable(Table):
    pass


def postgresql_code_block(sql: str) -> str:
    """Wraps the given SQL in a DO block, to allow multiple SQL statements
    to be executed with one call to `RawTable.raw()`"""
    # Inside a PL/pgSQL block, the statement before END must be terminated
    # with a semicolon, otherwise Postgres fails with "unexpected end of
    # function definition at end of input".
    sql = sql.rstrip()
    if not sql.endswith(";"):
        sql += ";"
    return f"""
    DO $nephthys_migration_block$
        BEGIN
        {sql}
        END
    $nephthys_migration_block$;
    """


def raw_migration(
    migration_id: str,
    app_name: str,
    description: str,
    forwards: str,
    backwards: str | None = None,
):
    manager = MigrationManager(
        migration_id=migration_id, app_name=app_name, description=description
    )

    async def run():
        await RawTable.raw(postgresql_code_block(forwards))

    manager.add_raw(run)

    if backwards:

        async def run_backwards():
            await RawTable.raw(postgresql_code_block(backwards))

        manager.add_raw_backwards(run_backwards)

    return manager
