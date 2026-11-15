class DocumentNotFound(Exception):
    """Missing, of another organization or not visible to the user (no enumeration)."""


class DocumentVersionNotFound(Exception):
    pass


class FolderNotFound(Exception):
    """Missing, of another organization or not visible to the user."""


class ProjectNotFound(Exception):
    """Missing, of another organization or not visible to the user."""


class TaskNotFound(Exception):
    """Missing, of another organization, of another project or not visible."""


class NotAllowed(Exception):
    """The user can see the resource but not change it."""


class InvalidFolder(Exception):
    """The folder is not of the document's project (or of the organization for
    organization documents), or the document is a task document (no folders)."""


class FolderNameAlreadyExists(Exception):
    pass


class FolderNotEmpty(Exception):
    pass


class FolderCycle(Exception):
    """A folder cannot be moved into itself or into one of its subfolders."""


class UnchangedFile(Exception):
    """The new version is the same file as the current one."""
