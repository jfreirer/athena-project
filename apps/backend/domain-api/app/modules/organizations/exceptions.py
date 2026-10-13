class OrganizationNotFound(Exception):
    def __init__(self, organization_id: object):
        super().__init__(f"Organization not found: {organization_id}")
        self.organization_id = organization_id


class DomainAlreadyInUse(Exception):
    def __init__(self, domain: str):
        super().__init__(f"Domain already in use: {domain}")
        self.domain = domain


class OrganizationNotEmpty(Exception):
    """The organization still owns tenant-scoped rows (members, teams...)."""

    def __init__(self, organization_id: object):
        super().__init__(f"Organization {organization_id} still has members or data")
        self.organization_id = organization_id
