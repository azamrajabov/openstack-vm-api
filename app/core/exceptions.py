"""
Custom exception hierarchy for the application.
Each exception maps to a specific HTTP status code.
"""


class AppException(Exception):
    """Base application exception."""

    def __init__(self, message: str, status_code: int = 500):
        self.message = message
        self.status_code = status_code
        super().__init__(self.message)


class VMNotFoundException(AppException):
    """Raised when a VM is not found."""

    def __init__(self, vm_id: str):
        super().__init__(
            message=f"VM '{vm_id}' not found",
            status_code=404,
        )


class InvalidStateTransitionError(AppException):
    """Raised when a VM action is invalid for its current state."""

    def __init__(self, vm_id: str, current_state: str, action: str):
        super().__init__(
            message=(
                f"Cannot perform '{action}' on VM '{vm_id}' "
                f"in state '{current_state}'"
            ),
            status_code=409,
        )


class VMAlreadyExistsError(AppException):
    """Raised when attempting to create a VM with a duplicate name."""

    def __init__(self, name: str):
        super().__init__(
            message=f"VM with name '{name}' already exists",
            status_code=409,
        )


class ProviderError(AppException):
    """Raised when the compute provider encounters an error."""

    def __init__(self, message: str):
        super().__init__(
            message=f"Compute provider error: {message}",
            status_code=502,
        )


class ValidationError(AppException):
    """Raised for business-level validation failures."""

    def __init__(self, message: str):
        super().__init__(message=message, status_code=422)
