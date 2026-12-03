"""Project-wide pytest fixtures.

The cache backend is Django's DatabaseCache (``django_cache_table``), and
pytest runs with ``--reuse-db``. Two things then leak cached objects between
tests:

* ``@pytest.mark.django_db(transaction=True)`` tests really commit, and the
  flush that cleans up after them only truncates model tables, not the cache
  table, so a cached ``StoreSettings`` outlives the row it was loaded from.
* ``--reuse-db`` keeps those stale cache rows across whole test runs.

A later test then gets a cached singleton with no row behind it, which is
exactly how ``store/tests/test_models.py`` failed only on a reused database.
Clearing the cache at session start and after every committing test removes
the leak without touching what any test asserts.
"""

from __future__ import annotations

from collections.abc import Iterator

import pytest
from django.core.cache import cache
from pytest_django import DjangoDbBlocker


@pytest.fixture(scope="session", autouse=True)
def _clear_cache_left_by_a_previous_run(
    django_db_setup: None, django_db_blocker: DjangoDbBlocker
) -> None:
    with django_db_blocker.unblock():
        cache.clear()


@pytest.fixture(autouse=True)
def _clear_cache_after_committing_tests(
    request: pytest.FixtureRequest, django_db_blocker: DjangoDbBlocker
) -> Iterator[None]:
    yield
    marker = request.node.get_closest_marker("django_db")
    if marker is not None and marker.kwargs.get("transaction"):
        with django_db_blocker.unblock():
            cache.clear()
