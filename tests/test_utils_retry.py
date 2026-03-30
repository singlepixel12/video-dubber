"""Tests for utils/retry.py — requests_with_retry and download_file."""

import os
from unittest.mock import MagicMock, call, patch

import pytest
import requests

from utils.retry import download_file, requests_with_retry


class TestRequestsWithRetry:
    def test_success_first_try(self):
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.raise_for_status = MagicMock()

        with patch("utils.retry.requests.request", return_value=mock_response):
            result = requests_with_retry("GET", "https://example.com/api")

        assert result is mock_response

    def test_429_retries_then_succeeds(self):
        fail_response = MagicMock()
        fail_response.status_code = 429

        ok_response = MagicMock()
        ok_response.status_code = 200
        ok_response.raise_for_status = MagicMock()

        with patch("utils.retry.requests.request", side_effect=[
            requests.HTTPError("429", response=fail_response),
            ok_response,
        ]), patch("utils.retry.time.sleep"):
            result = requests_with_retry("GET", "https://example.com", max_retries=2)

        assert result is ok_response

    def test_500_retries_then_succeeds(self):
        fail_response = MagicMock()
        fail_response.status_code = 500

        ok_response = MagicMock()
        ok_response.status_code = 200
        ok_response.raise_for_status = MagicMock()

        with patch("utils.retry.requests.request", side_effect=[
            requests.HTTPError("500", response=fail_response),
            ok_response,
        ]), patch("utils.retry.time.sleep"):
            result = requests_with_retry("GET", "https://example.com", max_retries=2)

        assert result is ok_response

    def test_connection_error_retries(self):
        ok_response = MagicMock()
        ok_response.status_code = 200
        ok_response.raise_for_status = MagicMock()

        with patch("utils.retry.requests.request", side_effect=[
            requests.ConnectionError("connection failed"),
            ok_response,
        ]), patch("utils.retry.time.sleep"):
            result = requests_with_retry("GET", "https://example.com", max_retries=1)

        assert result is ok_response

    def test_exhausted_retries_raises(self):
        with patch("utils.retry.requests.request", side_effect=requests.ConnectionError("fail")), \
             patch("utils.retry.time.sleep"):
            with pytest.raises(requests.ConnectionError):
                requests_with_retry("GET", "https://example.com", max_retries=2, base_delay=0.01)

    def test_exponential_backoff_delays(self):
        with patch("utils.retry.requests.request", side_effect=requests.ConnectionError("fail")), \
             patch("utils.retry.time.sleep") as mock_sleep:
            with pytest.raises(requests.ConnectionError):
                requests_with_retry("GET", "https://example.com", max_retries=3, base_delay=1.0)

        # Delays: 1*2^0=1, 1*2^1=2, 1*2^2=4
        assert mock_sleep.call_args_list == [call(1.0), call(2.0), call(4.0)]

    def test_4xx_retries_because_httperror_is_caught(self):
        """HTTPError from raise_for_status is caught by the retry loop,
        so 4xx errors are retried (same as 5xx). This documents actual behavior."""
        mock_response = MagicMock()
        mock_response.status_code = 404
        mock_response.raise_for_status.side_effect = requests.HTTPError("404")

        with patch("utils.retry.requests.request", return_value=mock_response) as mock_req, \
             patch("utils.retry.time.sleep"):
            with pytest.raises(requests.HTTPError):
                requests_with_retry("GET", "https://example.com", max_retries=2, base_delay=0.01)

        # 404 raises HTTPError which is caught → retries (3 total attempts)
        assert mock_req.call_count == 3

    def test_2xx_does_not_retry(self):
        """Successful responses return immediately."""
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.raise_for_status = MagicMock()

        with patch("utils.retry.requests.request", return_value=mock_response) as mock_req:
            result = requests_with_retry("GET", "https://example.com", max_retries=3)

        assert mock_req.call_count == 1
        assert result is mock_response

    def test_passes_kwargs(self):
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.raise_for_status = MagicMock()

        with patch("utils.retry.requests.request", return_value=mock_response) as mock_req:
            requests_with_retry(
                "POST", "https://example.com",
                json={"key": "value"},
                headers={"Auth": "token"},
            )

        mock_req.assert_called_once_with(
            "POST", "https://example.com",
            json={"key": "value"},
            headers={"Auth": "token"},
        )


class TestDownloadFile:
    def test_downloads_to_path(self, tmp_path):
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.raise_for_status = MagicMock()
        mock_response.iter_content.return_value = [b"chunk1", b"chunk2"]

        output = str(tmp_path / "downloaded.bin")

        with patch("utils.retry.requests_with_retry", return_value=mock_response):
            download_file("https://example.com/file.bin", output)

        assert os.path.isfile(output)
        with open(output, "rb") as f:
            assert f.read() == b"chunk1chunk2"

    def test_passes_kwargs(self, tmp_path):
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.raise_for_status = MagicMock()
        mock_response.iter_content.return_value = [b"data"]

        output = str(tmp_path / "downloaded.bin")

        with patch("utils.retry.requests_with_retry", return_value=mock_response) as mock_retry:
            download_file("https://example.com/file", output, headers={"X-Key": "k"})

        mock_retry.assert_called_once_with(
            "GET", "https://example.com/file",
            stream=True,
            headers={"X-Key": "k"},
        )
