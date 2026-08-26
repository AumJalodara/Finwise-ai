from fastapi import HTTPException, status

class CustomException(HTTPException):
    def __init__(self, status_code: int, message: str, errors: dict = None):
        super().__init__(status_code=status_code, detail=message)
        self.message = message
        self.errors = errors

class UnauthorizedException(CustomException):
    def __init__(self, message: str = "Invalid credentials or unauthorized access"):
        super().__init__(status_code=status.HTTP_401_UNAUTHORIZED, message=message)

class NotFoundException(CustomException):
    def __init__(self, message: str = "Resource not found"):
        super().__init__(status_code=status.HTTP_404_NOT_FOUND, message=message)

class BadRequestException(CustomException):
    def __init__(self, message: str = "Bad request", errors: dict = None):
        super().__init__(status_code=status.HTTP_400_BAD_REQUEST, message=message, errors=errors)

class ForbiddenException(CustomException):
    def __init__(self, message: str = "Permission denied"):
        super().__init__(status_code=status.HTTP_403_FORBIDDEN, message=message)
