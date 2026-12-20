class EmailAlreadyRegistered(Exception):
    def __init__(self, email: str):
        super().__init__(f"Email already registered: {email}")
        self.email = email


class IncorrectPassword(Exception):
    """The current password given to confirm a sensitive change is wrong."""

    def __init__(self):
        super().__init__("Current password is incorrect")


class CurrentPasswordRequired(Exception):
    """A sensitive change (e.g. the email) was requested without the current password."""

    def __init__(self):
        super().__init__("The current password is required to change the email")

