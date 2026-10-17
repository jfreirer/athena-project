class StatusNotFound(Exception):
    def __init__(self, status_id: object):
        super().__init__(f"Status not found in this project: {status_id}")
        self.status_id = status_id


class StatusNameAlreadyExists(Exception):
    def __init__(self, name: str):
        super().__init__(f"A status named '{name}' already exists in this project")
        self.name = name


class InitialStatusRequired(Exception):
    """The initial status cannot be deleted or unset: choose another initial status first."""


class StatusInUse(Exception):
    def __init__(self, task_count: int):
        super().__init__(f"{task_count} tasks are in this status")
        self.task_count = task_count


class InvalidWorkflowChange(Exception):
    """A request inconsistent with the workflow (unknown statuses, incomplete order...)."""

    def __init__(self, reason: str):
        super().__init__(reason)
        self.reason = reason
