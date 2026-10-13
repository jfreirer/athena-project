class InvalidCredentials(Exception):
    """Unknown email, wrong password or disabled user (deliberately indistinguishable)."""


class InvalidToken(Exception):
    """Malformed, expired or tampered token, or the user it refers to no longer exists."""
