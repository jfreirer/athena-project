class OrganizationNotFound(Exception):
    def __init__(self, organization_id: object):
        super().__init__(f"Organization not found: {organization_id}")
        self.organization_id = organization_id


class AlreadyMember(Exception):
    def __init__(self, user_id: object, organization_id: object):
        super().__init__(f"User {user_id} is already a member of organization {organization_id}")
        self.user_id = user_id
        self.organization_id = organization_id
