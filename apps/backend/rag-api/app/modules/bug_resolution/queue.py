"""Queue of the suggestions to generate (the rag.bug_resolution_suggestions table).
See app/core/table_queue.py."""

from app.core.table_queue import TableQueue

from .models import BugResolutionSuggestion

_queue = TableQueue(BugResolutionSuggestion)

claim = _queue.claim
set_stage = _queue.set_stage
finish = _queue.finish
fail = _queue.fail
recover_expired_leases = _queue.recover_expired_leases
