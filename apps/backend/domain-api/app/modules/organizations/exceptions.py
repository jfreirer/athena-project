class OrganizationNotFound(Exception):
    def __init__(self, organization_id: object):
        super().__init__(f"Organization not found: {organization_id}")
        self.organization_id = organization_id


class NameAlreadyInUse(Exception):
    def __init__(self, name: str):
        super().__init__(f"Name already in use: {name}")
        self.name = name


class OrganizationNotEmpty(Exception):
    """The organization still owns tenant-scoped rows (members, teams...)."""

    def __init__(self, organization_id: object):
        super().__init__(f"Organization {organization_id} still has members or data")
        self.organization_id = organization_id
