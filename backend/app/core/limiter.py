from slowapi import Limiter
from slowapi.util import get_remote_address

# Single shared limiter instance, keyed by client IP. Applied selectively
# (currently: authentication endpoints) via the @limiter.limit(...) decorator
# rather than globally, since most authenticated endpoints are already
# protected by JWT auth and don't need the same brute-force protections.
limiter = Limiter(key_func=get_remote_address)
