class CommentNotFound(Exception):
    def __init__(self, comment_id: object):
        super().__init__(f"Comment not found: {comment_id}")
        self.comment_id = comment_id


class NotCommentAuthor(Exception):
    """The action is reserved to the author of the comment (or, to delete it, an admin)."""
