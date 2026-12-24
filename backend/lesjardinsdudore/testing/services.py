"""Service fixtures."""

import os
from functools import partial

import pytest
from pytest_xdocker.compose import ComposeServer, PullPolicy

from lesjardinsdudore.http import HTTPSession


@pytest.fixture(scope="session")
def env_vars(compose_project_name, request):
    """Environment variables for the services."""
    root = request.config.rootpath.parent
    return {
        "COMPOSE_PROJECT_NAME": compose_project_name,
        "CERT_SELF_SIGNED": "1",
        "NC_PASSWORD": "test",
        "SERVER_HOSTNAME": "localhost",
        "PERMACULTURE_INGESTOR": "local",
        "PERMACULTURE_LOCAL_FILE": str(root / "permaculture/tests/integration/fixtures/plants.json"),
    }


@pytest.fixture(scope="session")
def env_file(env_vars, request):
    """Environment file containing `env_vars`.

    Cached for troubleshooting purposes.
    """
    env_file = request.config.cache.makedir("lesjardinsdudore") / "env"
    with env_file.open("w") as f:
        for k, v in env_vars.items():
            f.write(f"{k}={v}\n")

    return env_file


@pytest.fixture(scope="session")
def compose_server(env_file, process, request):
    """Compose server built from source, or for the prebuilt images tagged IMAGE_TAG."""
    image_tag = os.environ.get("IMAGE_TAG")
    return partial(
        ComposeServer,
        env_file=env_file,
        compose_files=[request.config.rootpath.parent / "compose.yml"],
        build=not image_tag,
        pull=PullPolicy.MISSING if image_tag else None,
        process=process,
    )


@pytest.fixture(scope="session")
def api_service(compose_server):
    """API service fixture."""
    server = compose_server("Application startup complete")
    with server.run("api") as service:
        yield service


@pytest.fixture(scope="session")
def api_session(api_service):
    """API HTTP session to the service fixture."""
    return HTTPSession(f"http://{api_service.ip}/")


@pytest.fixture(scope="session")
def biodynamics_service(compose_server):
    """Biodynamics service fixture."""
    server = compose_server("Application startup complete")
    with server.run("biodynamics") as service:
        yield service


@pytest.fixture(scope="session")
def biodynamics_session(biodynamics_service):
    """Biodynamics HTTP session to the service fixture."""
    return HTTPSession(f"http://{biodynamics_service.ip}/")


@pytest.fixture(scope="session")
def nginx_service(compose_server):
    """Nginx service fixture."""
    server = compose_server("start worker process")
    with server.run("nginx") as service:
        yield service


@pytest.fixture(scope="session")
def nginx_session(nginx_service):
    """Nginx HTTP session to the service fixture, over the self-signed dev cert."""
    session = HTTPSession(f"https://{nginx_service.ip}/")
    session.verify = False
    return session


@pytest.fixture(scope="session")
def permaculture_init(compose_server):
    """Permaculture service fixture."""
    server = compose_server("Ready")
    with server.run("permaculture-init") as service:
        yield service


@pytest.fixture(scope="session")
def permaculture_service(compose_server, permaculture_init):
    """Permaculture service fixture."""
    server = compose_server("Application startup complete")
    with server.run("permaculture") as service:
        yield service


@pytest.fixture(scope="session")
def permaculture_session(permaculture_service):
    """API HTTP session to the service fixture."""
    return HTTPSession(f"http://{permaculture_service.ip}/")
