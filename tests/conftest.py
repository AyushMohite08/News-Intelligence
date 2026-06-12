import os

import pytest


def require_integration() -> None:
    if os.getenv("RUN_INTEGRATION_TESTS") == "1":
        return
    pytest.skip("Set RUN_INTEGRATION_TESTS=1 to run integration tests.")
