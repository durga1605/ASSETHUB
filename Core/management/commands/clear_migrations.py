"""Command to clear migrations."""

import glob
import os

from django.conf import settings
from django.core.management.base import BaseCommand


class Command(BaseCommand):
    """Command to clear migrations."""

    help = (
        "Delete all migration files in the project, excluding the virtual environment."
    )

    def handle(self, *args, **kwargs):
        base_dir = settings.BASE_DIR

        migration_dirs = glob.glob(
            os.path.join(base_dir, "**/migrations"), recursive=True
        )

        for migration_dir in migration_dirs:
            # Skip if the path includes 'env', 'venv', or '.venv'
            if any(part in migration_dir for part in ("env", "venv", ".venv")):
                continue

            if os.path.isdir(migration_dir):
                for filename in os.listdir(migration_dir):
                    if filename != "__init__.py" and filename.endswith(".py"):
                        file_path = os.path.join(migration_dir, filename)
                        try:
                            os.remove(file_path)
                            self.stdout.write(f"Deleted: {file_path}")
                        except Exception as e:
                            self.stderr.write(f"Error deleting {file_path}: {str(e)}")

        self.stdout.write(self.style.SUCCESS("All migration files have been deleted."))
