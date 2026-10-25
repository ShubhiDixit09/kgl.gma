"""Exercise the repository-style fixture override that needs a real provider."""
import pytest


@pytest.fixture
def httpbin(httpbin):
    return httpbin


@pytest.fixture
def httpbin_secure(httpbin_secure):
    return httpbin_secure
