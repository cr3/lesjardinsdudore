"""Service fixtures."""

import os
from functools import partial

import pytest
from pytest_xdocker.compose import ComposeServer
from pytest_xdocker.network import get_open_subnet

from lesjardinsdudore.http import HTTPSession


@pytest.fixture(scope="session")
def env_vars():
    """Environment variables for the services."""
    return {
        "CERT_SELF_SIGNED": "1",
        "NC_PASSWORD": "test",
        "SERVER_HOSTNAME": "localhost",
        # A subnet of its own, so the tests don't clash with other stacks.
        "IPV4_NETWORK": str(get_open_subnet(network="lesjardinsdudore-test_default").network_address).rsplit(".", 1)[0],
    }


@pytest.fixture(scope="session")
def env_file(env_vars, request):
    """Environment file containing `env_vars`.

    Cached for troubleshooting purposes.
    """
    env_file = request.config.cache.makedir("compose") / "env"
    with env_file.open("w") as f:
        for k, v in env_vars.items():
            f.write(f"{k}={v}\n")

    return env_file


def compose_files(root, env=os.environ):
    """Compose files to build from source, or for the prebuilt images tagged IMAGE_TAG."""
    names = ["compose.yml", "compose.test.yml"]
    if not env.get("IMAGE_TAG"):
        names.append("compose.dev.yml")
    return [root / name for name in names]


@pytest.fixture(scope="session")
def compose_server(env_file, process, request):
    """Compose server built from source, or for the prebuilt images tagged IMAGE_TAG."""
    return partial(
        ComposeServer,
        env_file=env_file,
        compose_files=compose_files(request.config.rootpath.parent),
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
