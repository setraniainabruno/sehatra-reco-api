from pathlib import Path

from django.conf import settings
from django.test.runner import DiscoverRunner


class SrcDiscoverRunner(DiscoverRunner):
    """Run the tests of every module found in `src/` when no label is given.

    `python manage.py test` therefore works out of the box, and
    `python manage.py test popularity` still runs a single module.
    """

    def build_suite(self, test_labels=None, **kwargs):
        if not test_labels:
            src = Path(settings.SRC_DIR)
            test_labels = sorted(
                path.name for path in src.iterdir() if (path / "__init__.py").exists()
            )
        return super().build_suite(test_labels, **kwargs)
