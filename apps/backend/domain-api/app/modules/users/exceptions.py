class EmailAlreadyRegistered(Exception):
    def __init__(self, email: str):
        super().__init__(f"Email already registered: {email}")
        self.email = email


class OrganizationNotFound(Exception):
    def __init__(self, organization_id: object):
        super().__init__(f"Organization not found: {organization_id}")
        self.organization_id = organization_id
