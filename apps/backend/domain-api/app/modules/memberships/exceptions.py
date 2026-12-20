from app.modules.organizations.exceptions import OrganizationNotFound

__all__ = [
    "AlreadyMember",
    "LastAdmin",
    "MembershipNotFound",
    "OrganizationNotFound",
    "SuperadminRequired",
    "UserNotFound",
]


class AlreadyMember(Exception):
    def __init__(self, user_id: object, organization_id: object):
        super().__init__(f"User {user_id} is already a member of organization {organization_id}")
        self.user_id = user_id
        self.organization_id = organization_id


class MembershipNotFound(Exception):
    def __init__(self, user_id: object, organization_id: object):
        super().__init__(f"User {user_id} is not a member of organization {organization_id}")
        self.user_id = user_id
        self.organization_id = organization_id


class UserNotFound(Exception):
    """No user with that email and no password was given to create it."""

    def __init__(self, email: str):
        super().__init__(f"No user registered with email {email}")
        self.email = email


class LastAdmin(Exception):
    """The change would leave the organization without any admin."""

    def __init__(self, organization_id: object):
        super().__init__(f"Organization {organization_id} must keep at least one admin")
        self.organization_id = organization_id


class SuperadminRequired(Exception):
    """Only a superadmin may create superadmin accounts or edit/remove them."""

