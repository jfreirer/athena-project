class TimeEntryNotFound(Exception):
    def __init__(self, time_entry_id: object):
        super().__init__(f"Time entry not found: {time_entry_id}")
        self.time_entry_id = time_entry_id


class InvalidTimeEntry(Exception):
    """An entry the rules do not allow (on an epic, in the future...)."""

    def __init__(self, reason: str):
        super().__init__(reason)
        self.reason = reason


class NotEntryAuthor(Exception):
    """Only the author of an entry (or a project admin) can change or delete it."""
