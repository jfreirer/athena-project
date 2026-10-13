class TeamNotFound(Exception):
    def __init__(self, team_id: object):
        super().__init__(f"Team not found: {team_id}")
        self.team_id = team_id


class TeamNameAlreadyExists(Exception):
    def __init__(self, name: str):
        super().__init__(f"A team named '{name}' already exists in this organization")
        self.name = name


class UserNotInOrganization(Exception):
    def __init__(self, user_id: object):
        super().__init__(f"User {user_id} is not a member of this organization")
        self.user_id = user_id


class AlreadyTeamMember(Exception):
    def __init__(self, user_id: object, team_id: object):
        super().__init__(f"User {user_id} is already a member of team {team_id}")
        self.user_id = user_id
        self.team_id = team_id


class TeamMemberNotFound(Exception):
    def __init__(self, user_id: object, team_id: object):
        super().__init__(f"User {user_id} is not a member of team {team_id}")
        self.user_id = user_id
        self.team_id = team_id
