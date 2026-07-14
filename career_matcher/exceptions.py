class CareerMatcherError(Exception):
    """Base user-safe error."""


class UnsupportedCareerSiteError(CareerMatcherError):
    pass


class PermissionOrBlockedError(CareerMatcherError):
    pass


class JobDiscoveryError(CareerMatcherError):
    pass


class JobParsingError(CareerMatcherError):
    pass


class ScanCancelledError(CareerMatcherError):
    pass

