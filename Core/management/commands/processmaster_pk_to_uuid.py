"""One-off: convert ProcessMaster.id from bigint to uuid (PostgreSQL only)."""

import uuid

from django.apps import apps
from django.core.management.base import BaseCommand, CommandError
from django.db import connection, transaction


class Command(BaseCommand):
    help = (
        "Alter ProcessMaster primary key from bigint to uuid. "
        "PostgreSQL only. Safe to re-run if id is already uuid."
    )

    def handle(self, *args, **options):
        if connection.vendor != "postgresql":
            raise CommandError("This command only supports PostgreSQL.")

        ProcessMaster = apps.get_model("Core", "ProcessMaster")
        table = ProcessMaster._meta.db_table
        qn = connection.ops.quote_name
        t = qn(table)
        col_id = qn("id")
        tmp = qn("id_uuid_tmp")

        with transaction.atomic():
            with connection.cursor() as cursor:
                cursor.execute(
                    """
                    SELECT pg_catalog.format_type(a.atttypid, a.atttypmod)
                    FROM pg_catalog.pg_attribute a
                    JOIN pg_catalog.pg_class c ON a.attrelid = c.oid
                    JOIN pg_catalog.pg_namespace n ON c.relnamespace = n.oid
                    WHERE pg_catalog.pg_table_is_visible(c.oid)
                      AND c.relname = %s
                      AND a.attname = 'id'
                      AND a.attnum > 0
                      AND NOT a.attisdropped
                    """,
                    [table],
                )
                row = cursor.fetchone()
                if not row:
                    raise CommandError(f'Table {table} or column "id" not found.')
                pg_type = (row[0] or "").lower()
                if "uuid" in pg_type:
                    self.stdout.write(
                        self.style.SUCCESS('"id" is already uuid. Nothing to do.')
                    )
                    return
                if "int" not in pg_type:
                    raise CommandError(
                        f'Expected integer-like type for "id", got {row[0]!r}. Abort.'
                    )

                cursor.execute(f"ALTER TABLE {t} DROP COLUMN IF EXISTS {tmp}")
                cursor.execute(f"ALTER TABLE {t} ADD COLUMN {tmp} uuid NULL")

                cursor.execute(f"SELECT {col_id} FROM {t}")
                for (pk,) in cursor.fetchall():
                    cursor.execute(
                        f"UPDATE {t} SET {tmp} = %s WHERE {col_id} = %s",
                        [str(uuid.uuid4()), pk],
                    )

                cursor.execute(
                    """
                    SELECT c.conname
                    FROM pg_constraint c
                    JOIN pg_class r ON r.oid = c.conrelid
                    WHERE r.relname = %s AND c.contype = 'p'
                    LIMIT 1
                    """,
                    [table],
                )
                pk_row = cursor.fetchone()
                if not pk_row:
                    raise CommandError("No primary key constraint found on table.")
                pk_name = qn(pk_row[0])
                cursor.execute(f"ALTER TABLE {t} DROP CONSTRAINT {pk_name}")
                cursor.execute(f"ALTER TABLE {t} DROP COLUMN {col_id}")
                cursor.execute(f"ALTER TABLE {t} RENAME COLUMN {tmp} TO {col_id}")
                cursor.execute(f"ALTER TABLE {t} ALTER COLUMN {col_id} SET NOT NULL")
                cursor.execute(f"ALTER TABLE {t} ADD PRIMARY KEY ({col_id})")

        self.stdout.write(
            self.style.SUCCESS(
                f"ProcessMaster table {table}: primary key is now uuid. "
                "Old integer ids were replaced (not preserved)."
            )
        )
