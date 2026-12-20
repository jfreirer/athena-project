import datetime

from pydantic import BaseModel


class FlowWeekRead(BaseModel):
    # Monday of the week
    week_start: datetime.date
    # Tasks and bugs created in the week
    created: int
    # Tasks and bugs moved to a finished status in the week (each one counted once)
    completed: int


class FlowRead(BaseModel):
    by_week: list[FlowWeekRead]
    created_total: int
    completed_total: int


class EstimatePointRead(BaseModel):
    """A finished task or bug with an estimate: the estimate against the time it took."""

    # ATH-12
    key: str
    title: str
    estimate_minutes: int
    # Minutes logged on it and everything below it
    actual_minutes: int


class EstimatesRead(BaseModel):
    points: list[EstimatePointRead]


class StatusCountRead(BaseModel):
    # Code of the status (todo, in_progress...), with its name for the people
    status: str
    name: str
    count: int


class BacklogRead(BaseModel):
    """Tasks and bugs created in the period, as they are now."""

    by_status: list[StatusCountRead]
    total: int
    # Not finished and past their due date
    overdue: int
    # Not finished and without estimate
    without_estimate: int
    # Without a description (empty or blank)
    without_description: int


class AnalysisRead(BaseModel):
    """Analysis of the project in a period (both ends included; open if omitted)."""

    date_from: datetime.date | None
    date_to: datetime.date | None
    flow: FlowRead
    estimates: EstimatesRead
    backlog: BacklogRead
