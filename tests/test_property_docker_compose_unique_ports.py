# Feature: bookstore-microservice, Property 17: Docker Compose unique ports
"""
Property-based test for Docker Compose unique host port mappings.

**Validates: Requirements 11.3**

Property 17: For any pair of services defined in docker-compose.yml,
their assigned host ports should be distinct.

This is a deterministic test that parses the actual docker-compose.yml
file and verifies structural correctness.
"""

import os
import yaml
import pytest

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

COMPOSE_FILE = os.path.join(
    os.path.dirname(__file__),
    "..",
    "bookstore-microservice",
    "docker-compose.yml",
)


def load_compose():
    """Load and return the parsed docker-compose.yml."""
    with open(COMPOSE_FILE, "r") as f:
        return yaml.safe_load(f)


def extract_host_ports(compose_data):
    """
    Extract all host port mappings from every service in the compose file.

    Returns a list of (service_name, host_port) tuples.
    """
    results = []
    services = compose_data.get("services", {})
    for service_name, service_config in services.items():
        ports = service_config.get("ports", [])
        for port_mapping in ports:
            # Port mappings can be "HOST:CONTAINER" strings or integers
            mapping_str = str(port_mapping)
            if ":" in mapping_str:
                host_port = mapping_str.split(":")[0].strip('"').strip("'")
            else:
                host_port = mapping_str
            results.append((service_name, host_port))
    return results


# ---------------------------------------------------------------------------
# Tests
# ---------------------------------------------------------------------------

class TestDockerComposeUniquePorts:
    """Property 17 – Docker Compose unique ports."""

    def test_compose_file_exists(self):
        """The docker-compose.yml file must exist."""
        assert os.path.isfile(COMPOSE_FILE), (
            f"docker-compose.yml not found at {COMPOSE_FILE}"
        )

    def test_exactly_12_services(self):
        """The compose file must define exactly 12 services."""
        compose_data = load_compose()
        services = compose_data.get("services", {})
        assert len(services) == 12, (
            f"Expected 12 services, found {len(services)}: {list(services.keys())}"
        )

    def test_all_host_ports_are_unique(self):
        """
        All host port mappings across all services must be distinct.
        No two services should bind to the same host port.
        """
        compose_data = load_compose()
        port_mappings = extract_host_ports(compose_data)

        # Collect host ports and track which service uses each
        seen = {}
        duplicates = []
        for service_name, host_port in port_mappings:
            if host_port in seen:
                duplicates.append(
                    f"Port {host_port} used by both "
                    f"'{seen[host_port]}' and '{service_name}'"
                )
            else:
                seen[host_port] = service_name

        assert not duplicates, (
            f"Duplicate host ports found: {'; '.join(duplicates)}"
        )

    def test_every_service_has_a_port(self):
        """Every service in the compose file should expose at least one port."""
        compose_data = load_compose()
        services = compose_data.get("services", {})
        missing = [
            name for name, cfg in services.items()
            if not cfg.get("ports")
        ]
        assert not missing, (
            f"Services without port mappings: {missing}"
        )
