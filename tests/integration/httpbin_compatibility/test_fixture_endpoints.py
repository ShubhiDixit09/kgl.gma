"""Local fixture integration tests, not Kaggle task or grading tests."""
import json
import ssl
from urllib.error import URLError
from urllib.request import HTTPSHandler, ProxyHandler, build_opener

import pytest
from pytest_httpbin import certs


def test_http_fixture_override_serves_json(httpbin):
    opener = build_opener(ProxyHandler({}))
    with opener.open(httpbin.url + '/get?probe=ok', timeout=5) as response:
        assert response.status == 200
        assert json.load(response)['args'] == {'probe': 'ok'}


def test_https_fixture_verifies_certificate(httpbin_secure):
    context = ssl.create_default_context(cafile=certs.where())
    assert context.verify_mode == ssl.CERT_REQUIRED
    assert context.check_hostname
    opener = build_opener(ProxyHandler({}), HTTPSHandler(context=context))
    with opener.open(httpbin_secure.url + '/get?probe=tls', timeout=5) as response:
        assert response.status == 200
        assert json.load(response)['args'] == {'probe': 'tls'}


def test_private_fixture_certificate_requires_its_ca(httpbin_secure):
    opener = build_opener(ProxyHandler({}), HTTPSHandler(context=ssl.create_default_context()))
    with pytest.raises(URLError) as error:
        opener.open(httpbin_secure.url + '/get', timeout=5)
    assert isinstance(error.value.reason, ssl.SSLCertVerificationError)
