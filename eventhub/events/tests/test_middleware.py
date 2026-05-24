"""
Unit tests for RequestLoggingMiddleware.

Tests verify that the middleware:
  - Calls get_response exactly once
  - Logs method, path, status code, and duration via logger.info
  - Returns the response unchanged
"""

from unittest.mock import MagicMock, patch

import pytest
from django.test import RequestFactory

from events.middleware import RequestLoggingMiddleware


class TestRequestLoggingMiddleware:

    def setup_method(self):
        self.factory = RequestFactory()

    def _make_response(self, status_code=200):
        response = MagicMock()
        response.status_code = status_code
        return response

    def test_middleware_calls_get_response(self):
        mock_response  = self._make_response()
        get_response   = MagicMock(return_value=mock_response)
        middleware      = RequestLoggingMiddleware(get_response)
        request        = self.factory.get('/api/events/')

        middleware(request)

        get_response.assert_called_once_with(request)

    def test_middleware_returns_response_unchanged(self):
        mock_response = self._make_response(status_code=201)
        middleware     = RequestLoggingMiddleware(lambda r: mock_response)
        request        = self.factory.post('/api/events/')

        result = middleware(request)

        assert result is mock_response

    def test_middleware_logs_request(self):
        mock_response = self._make_response(status_code=200)
        middleware     = RequestLoggingMiddleware(lambda r: mock_response)
        request        = self.factory.get('/api/events/')

        with patch('events.middleware.logger') as mock_logger:
            middleware(request)
            mock_logger.info.assert_called_once()
            call_args = mock_logger.info.call_args
            log_str   = call_args[0][0] % call_args[0][1:]
            assert 'GET' in log_str
            assert '/api/events/' in log_str
            assert '200' in log_str

    def test_middleware_logs_duration(self):
        mock_response = self._make_response()
        middleware     = RequestLoggingMiddleware(lambda r: mock_response)
        request        = self.factory.get('/api/events/')

        with patch('events.middleware.logger') as mock_logger:
            middleware(request)
            call_args = mock_logger.info.call_args
            assert len(call_args[0]) >= 4

    def test_middleware_logs_status_code(self):
        mock_response = self._make_response(status_code=404)
        middleware     = RequestLoggingMiddleware(lambda r: mock_response)
        request        = self.factory.get('/api/nonexistent/')

        with patch('events.middleware.logger') as mock_logger:
            middleware(request)
            call_args = mock_logger.info.call_args
            log_str   = call_args[0][0] % call_args[0][1:]
            assert '404' in log_str

    def test_middleware_passes_request_to_get_response(self):
        received_requests = []

        def capture_get_response(req):
            received_requests.append(req)
            return self._make_response()

        middleware = RequestLoggingMiddleware(capture_get_response)
        request    = self.factory.delete('/api/events/1/')

        middleware(request)

        assert len(received_requests) == 1
        assert received_requests[0] is request

    def test_middleware_logs_exception_and_reraises(self):
        def raise_error(r):
            raise ValueError("Test error")

        middleware = RequestLoggingMiddleware(raise_error)
        request    = self.factory.get('/api/events/')

        with patch('events.middleware.logger') as mock_logger:
            with pytest.raises(ValueError):
                middleware(request)
            mock_logger.exception.assert_called_once()
            call_args = mock_logger.exception.call_args
            log_str   = call_args[0][0] % call_args[0][1:]
            assert 'error' in log_str
