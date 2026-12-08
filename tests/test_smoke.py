import recap_agent


def test_package_imports() -> None:
    assert callable(recap_agent.main)
