"""
EventHub request logging middleware.

Design notes:
- __init__ stores get_response (the next middleware/view in the chain).
- __call__ wraps the request/response cycle with timing and structured logging.
- The middleware depends on a callable (DIP) — it doesn't care what Django puts
  behind get_response, only that it can be called with a request.
"""

import logging
import time

logger = logging.getLogger(__name__)


class RequestLoggingMiddleware:

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        start_time = time.time()

        try:
            response = self.get_response(request)
        except Exception:
            duration = time.time() - start_time
            logger.exception(
                "%s %s - error - %.3fs",
                request.method,
                request.path,
                duration,
            )
            raise

        duration = time.time() - start_time
        logger.info(
            "%s %s - %d - %.3fs",
            request.method,
            request.path,
            response.status_code,
            duration,
        )

        return response
