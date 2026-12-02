"""Unit tests for the services testing module."""

from pathlib import Path

from lesjardinsdudore.testing.services import compose_files


def test_compose_files_from_source():
    """Without IMAGE_TAG, the compose files should include compose.dev.yml to build from source."""
    assert compose_files(Path("root"), env={}) == [
        Path("root/compose.yml"),
        Path("root/compose.test.yml"),
        Path("root/compose.dev.yml"),
    ]


def test_compose_files_for_image_tag():
    """With IMAGE_TAG, the compose files should leave out compose.dev.yml to run the prebuilt images."""
    assert compose_files(Path("root"), env={"IMAGE_TAG": "sha"}) == [
        Path("root/compose.yml"),
        Path("root/compose.test.yml"),
    ]
