from flask import request
from flask_limiter import Limiter
from flask_limiter.util import get_remote_address
from flask_caching import Cache


def rate_limit_key():
    # Skip rate limiting for OPTIONS preflight requests
    if request.method == "OPTIONS":
        return None
    return get_remote_address()


cache = Cache()
limiter = Limiter(
    rate_limit_key,  # type: ignore[arg-type]
    default_limits=["200 per day", "50 per hour"],
    storage_uri="memory://",
)