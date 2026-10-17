class TaskNotFound(Exception):
    def __init__(self, number: object):
        super().__init__(f"Task not found: {number}")
        self.number = number


class InvalidTaskParent(Exception):
    """The parent does not exist in the project or its type does not fit the hierarchy."""

    def __init__(self, reason: str):
        super().__init__(reason)
        self.reason = reason


class AssigneeNotInProject(Exception):
    def __init__(self, user_id: object):
        super().__init__(f"User {user_id} is not a member of this project")
        self.user_id = user_id


class StatusNotInProject(Exception):
    def __init__(self, status_id: object):
        super().__init__(f"Status {status_id} does not exist in this project")
        self.status_id = status_id


class TransitionNotAllowed(Exception):
    """The workflow has no transition from the current status to the requested one."""

    def __init__(self, from_status: str, to_status: str):
        super().__init__(f"The workflow does not allow moving from '{from_status}' to '{to_status}'")
        self.from_status = from_status
        self.to_status = to_status


class BugDetailsNotAllowed(Exception):
    """Bug details were sent for a work item that is not a bug."""


class EstimateNotAllowed(Exception):
    """An estimate was sent for an epic or a subtask (only tasks and bugs have one)."""
