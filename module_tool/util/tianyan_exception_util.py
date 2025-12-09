class TianYanChaException(Exception):
    def __init__(self, error_code, reason):
        super().__init__(f"Error {error_code}: {reason}")
        self.error_code = error_code
        self.reason = reason
        self.detail = f"Error {error_code}: {reason}"


class RequestFailed(TianYanChaException):
    def __init__(self, reason):
        super().__init__(300001, reason)


class AccountInvalid(TianYanChaException):
    def __init__(self, reason):
        super().__init__(300002, reason)


class AccountExpired(TianYanChaException):
    def __init__(self, reason):
        super().__init__(300003, reason)


class AccessFrequencyTooFast(TianYanChaException):
    def __init__(self, reason):
        super().__init__(300004, reason)


class NoPermission(TianYanChaException):
    def __init__(self, reason):
        super().__init__(300005, reason)


class InsufficientBalance(TianYanChaException):
    def __init__(self, reason):
        super().__init__(300006, reason)


class InsufficientQuota(TianYanChaException):
    def __init__(self, reason):
        super().__init__(300007, reason)


class MissingParameters(TianYanChaException):
    def __init__(self, reason):
        super().__init__(300008, reason)


class AccountInfoIncorrect(TianYanChaException):
    def __init__(self, reason):
        super().__init__(300009, reason)


class URLNotFound(TianYanChaException):
    def __init__(self, reason):
        super().__init__(300010, reason)


class IPNoPermission(TianYanChaException):
    def __init__(self, reason):
        super().__init__(300011, reason)


class ReportGenerating(TianYanChaException):
    def __init__(self, reason):
        super().__init__(300012, reason)