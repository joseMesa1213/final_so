"""Why a service refused an operation, without HTTP in it. `smarthive.api.errors` turns each one into a
problem document (404, 409 or 422) with the same title and detail."""


class ServiceError(Exception):
    def __init__(self, title: str, detail: str | None = None) -> None:
        super().__init__(title)
        self.title = title
        self.detail = detail


class NotFound(ServiceError):
    """The thing does not exist, or the caller may not see it (both look the same from outside)."""


class Conflict(ServiceError):
    """The current state does not allow the operation."""


class Invalid(ServiceError):
    """The request is well formed but its values break a rule."""
