class ProjectNotFound(Exception):
    def __init__(self, project_id: object):
        super().__init__(f"Project not found: {project_id}")
        self.project_id = project_id


class ProjectKeyAlreadyExists(Exception):
    def __init__(self, key: str):
        super().__init__(f"A project with key '{key}' already exists in this organization")
        self.key = key


class ProjectNameAlreadyExists(Exception):
    def __init__(self, name: str):
        super().__init__(f"A project named '{name}' already exists in this organization")
        self.name = name


class UserNotInOrganization(Exception):
    def __init__(self, user_id: object):
        super().__init__(f"User {user_id} is not a member of this organization")
        self.user_id = user_id


class AlreadyProjectMember(Exception):
    def __init__(self, user_id: object, project_id: object):
        super().__init__(f"User {user_id} is already a member of project {project_id}")
        self.user_id = user_id
        self.project_id = project_id


class ProjectMemberNotFound(Exception):
    def __init__(self, user_id: object, project_id: object):
        super().__init__(f"User {user_id} is not a member of project {project_id}")
        self.user_id = user_id
        self.project_id = project_id
