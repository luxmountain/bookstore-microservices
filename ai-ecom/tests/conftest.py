"""Cấu hình Hypothesis và pytest cho property-based testing."""

from hypothesis import settings, HealthCheck

# Cấu hình mặc định: tối thiểu 100 examples mỗi test (theo design doc)
settings.register_profile(
    "default",
    max_examples=100,
    suppress_health_check=[HealthCheck.too_slow],
)

settings.register_profile(
    "ci",
    max_examples=200,
    suppress_health_check=[HealthCheck.too_slow],
)

settings.load_profile("default")
