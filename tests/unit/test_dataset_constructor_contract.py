"""Tests for the stable dataset constructor contract."""

from pathlib import Path

import pandas as pd
import pytest

from zen_creator import Dataset, DatasetCollection, MetaData


def test_dataset_override_accepts_only_optional_source_path(tmp_path: Path) -> None:
    """A conforming override may initialize internal state before loading."""

    class ConformingDataset(Dataset[pd.DataFrame]):
        name = "conforming_constructor_dataset"

        def __init__(self, source_path: Path | str | None = None) -> None:
            self.initialized = True
            super().__init__(source_path)

        def _set_metadata(self) -> MetaData:
            return MetaData(
                name=self.name,
                title="Test",
                author=["Test"],
                publication="Test",
                publication_year=2026,
            )

        def _set_path(self) -> Path | None:
            return self.source_path

        def _set_data(self) -> pd.DataFrame:
            return pd.DataFrame({"value": [1]})

    assert ConformingDataset(tmp_path).initialized


@pytest.mark.parametrize(
    "definition",
    [
        "def __init__(self, source_path=None, settings=None): pass",
        "def __init__(self, *args): pass",
        "def __init__(self, **kwargs): pass",
        "def __init__(self, path=None): pass",
        "def __init__(self, source_path): pass",
    ],
)
def test_dataset_rejects_unstable_constructor_signatures(definition: str) -> None:
    """Settings, variadics, renamed inputs, and required paths are rejected."""
    namespace = {"Dataset": Dataset, "pd": pd}
    source = (
        "class InvalidDataset(Dataset[pd.DataFrame]):\n"
        "    name = 'invalid_constructor_dataset'\n"
        f"    {definition}\n"
    )
    with pytest.raises(TypeError, match="source_path=None"):
        exec(source, namespace)


def test_collection_rejects_additional_constructor_input() -> None:
    """Dataset collections use the same constructor contract."""
    with pytest.raises(TypeError, match="source_path=None"):

        class InvalidCollection(DatasetCollection):
            name = "invalid_constructor_collection"

            def __init__(self, source_path=None, settings=None) -> None:
                super().__init__(source_path)

            def _get_data(self):
                return {}


def test_singleton_reuse_requires_the_same_source_path(tmp_path: Path) -> None:
    """A singleton cannot silently reuse data loaded from another directory."""
    calls = 0

    class EagerDataset(Dataset[pd.DataFrame]):
        name = "source_path_validation_dataset"

        def _set_metadata(self) -> MetaData:
            return MetaData(
                name=self.name,
                title="Test",
                author=["Test"],
                publication="Test",
                publication_year=2026,
            )

        def _set_path(self) -> Path | None:
            return self.source_path

        def _set_data(self) -> pd.DataFrame:
            nonlocal calls
            calls += 1
            return pd.DataFrame({"value": [1]})

    first = EagerDataset(tmp_path)
    assert EagerDataset(tmp_path / ".") is first
    assert calls == 1

    other_path = tmp_path / "other"
    other_path.mkdir()
    with pytest.raises(ValueError, match="already created"):
        EagerDataset(other_path)
