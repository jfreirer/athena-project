"""Search and sorting shared by list endpoints.

Usage in a router::

    async def list_things(
        sorting: Annotated[Sorting[ThingSort], Depends(sorting_params(ThingSort, ThingSort.NAME))],
        search: SearchTerm = None,
        ...
    )

and in a repository::

    .where(contains(search, Thing.name, Thing.description))
    .order_by(*order_by(SORT_COLUMNS[sorting.sort], sorting.order, Thing.thing_id))
"""

from collections.abc import Callable
from dataclasses import dataclass
from enum import StrEnum
from typing import Annotated, Any

from fastapi import Query
from sqlalchemy import ColumnElement, or_, true


class SortOrder(StrEnum):
    ASC = "asc"
    DESC = "desc"


@dataclass(frozen=True, slots=True)
class Sorting[S: StrEnum]:
    sort: S
    order: SortOrder


def sorting_params[S: StrEnum](
    fields: type[S], default: S
) -> Callable[..., Sorting[S]]:
    """Dependency factory for the ``sort`` and ``order`` query parameters of a listing."""

    def get_sorting(
        sort: Annotated[fields, Query(description="Field to sort by")] = default,  # type: ignore[valid-type]
        order: Annotated[SortOrder, Query(description="asc or desc")] = SortOrder.ASC,
    ) -> Sorting[S]:
        return Sorting(sort=sort, order=order)

    return get_sorting


# Text searched in a listing (trimmed by ``contains``)
SearchTerm = Annotated[
    str | None, Query(max_length=255, description="Case-insensitive text contained in the listed fields")
]


def contains(search: str | None, *columns: Any) -> ColumnElement[bool]:
    """Case-insensitive "contains" on any of ``columns``. LIKE wildcards in the term
    are matched literally. No filter for an empty term."""
    search = search.strip() if search else ""
    if not search:
        return true()
    escaped = search.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
    pattern = f"%{escaped}%"
    return or_(*(column.ilike(pattern, escape="\\") for column in columns))


def order_by(columns: Any | tuple[Any, ...], order: SortOrder, *tiebreakers: Any) -> list[Any]:
    """ORDER BY clauses for a sort field.

    ``columns``: the field, or a tuple (field, secondary keys...). Only the field follows
    ``order`` (NULLs always last); secondary keys and ``tiebreakers`` stay ascending, so
    e.g. sorting by role descending still lists names A-Z inside each role, and pages are
    stable even when values repeat.
    """
    field, *secondary = columns if isinstance(columns, tuple) else (columns,)
    primary = (field.asc() if order == SortOrder.ASC else field.desc()).nulls_last()
    return [primary, *(column.asc() for column in (*secondary, *tiebreakers))]
