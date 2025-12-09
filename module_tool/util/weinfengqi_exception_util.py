class WeiFengQiException(Exception):
    def __init__(self, code, message):
        super().__init__(f"Error {code}: {message}")
        self.code = code
        self.message = message
        self.detail = f"Error {code}: {message}"


class WFQSystemError(WeiFengQiException):
    def __init__(self, code, message):
        super().__init__(code=code, message=message)


class WFQRequestFailed(WeiFengQiException):
    def __init__(self, code, message):
        super().__init__(code, message)


class NoResult(WeiFengQiException):
    def __init__(self, message):
        super().__init__(201, message)
