from abc import ABCMeta
from inspect import Parameter, signature
from pathlib import Path
from typing import Any, TypeVar, cast

_T = TypeVar("_T")


def validate_source_path_constructor(cls: type) -> None:
    """Validate that a dataset constructor accepts only an optional source path."""
    parameters = list(signature(cast(Any, cls).__init__).parameters.values())
    valid = (
        len(parameters) == 2
        and parameters[0].name == "self"
        and parameters[0].kind
        in {Parameter.POSITIONAL_ONLY, Parameter.POSITIONAL_OR_KEYWORD}
        and parameters[1].name == "source_path"
        and parameters[1].kind == Parameter.POSITIONAL_OR_KEYWORD
        and parameters[1].default is None
    )
    if not valid:
        raise TypeError(
            f"{cls.__name__}.__init__ must accept exactly "
            "'(self, source_path=None)'. Dataset settings and other mutable "
            "inputs must be passed to getter methods instead."
        )


def _normalize_source_path(source_path: object) -> Path | None:
    """Return a canonical source path for singleton compatibility checks."""
    if source_path is None:
        return None
    if not isinstance(source_path, (str, Path)):
        raise TypeError(
            "source_path must be a string, pathlib.Path, or None, got "
            f"{type(source_path).__name__}."
        )
    return Path(source_path).resolve()


class SingletonRegistryMeta(ABCMeta):
    """A generic metaclass for singleton + automatic registry behavior."""

    _registries: dict[type, dict[str, object]] = {}

    def __call__(cls: type[_T], *args: Any, **kwargs: Any) -> _T:
        """
        Ensure singleton behavior per class.
        Creates a registry for this class type if it doesn't exist.

        """
        meta = cast(SingletonRegistryMeta, cls)
        registry = meta._registries.setdefault(cls, {})

        # Check for existing instance in registry by name (if the name is set)
        class_name = getattr(cls, "name", None)
        if isinstance(class_name, str) and class_name in registry:
            instance = registry[class_name]
            requested_source_path = args[0] if args else kwargs.get("source_path")
            requested_path = _normalize_source_path(requested_source_path)
            instance_path = _normalize_source_path(
                getattr(instance, "source_path", None)
            )
            if requested_path != instance_path:
                raise ValueError(
                    f"Singleton dataset '{class_name}' was already created with "
                    f"source_path={instance_path!s}, but was requested with "
                    f"source_path={requested_path!s}."
                )
            return cast(_T, instance)

        # Create a new instance using the parent class's `__call__`
        instance = super().__call__(*args, **kwargs)  # type: ignore[misc]

        # Register the instance if it has a 'name' attribute
        instance_name = getattr(instance, "name", None)
        if isinstance(instance_name, str):
            registry[instance_name] = instance

        # Check if the class has a parent (for subclassing support)
        meta._register_in_parents(instance)

        return cast(_T, instance)

    def _register_in_parents(cls, instance: object) -> None:
        """Register the instance in parent class registries, up to the first class
        with the SingletonRegistryMeta metaclass."""
        # Check if the class has a parent (for subclassing support)
        parent_class = cls.__base__

        # Stop if the parent class is the base class of SingletonRegistryMeta
        if parent_class is not object and isinstance(
            parent_class, SingletonRegistryMeta
        ):
            parent_registry = parent_class._registries.setdefault(parent_class, {})

            # Only register in the parent registry if it's not already registered
            instance_name = getattr(instance, "name", None)
            if isinstance(instance_name, str) and instance_name not in parent_registry:
                parent_registry[instance_name] = instance

            # Recursively register in the parent's parent (up the hierarchy) if
            # necessary
            parent_class._register_in_parents(instance)

    def get_by_name(cls: type[_T], name: str) -> _T:
        """Return the singleton instance of this class type by name."""
        meta = cast(SingletonRegistryMeta, cls)
        registry = meta._registries.get(cls, {})
        if name not in registry:
            raise ValueError(f"Unknown {cls.__name__} '{name}'")
        return cast(_T, registry[name])

    @property
    def registry(cls: type[_T]) -> dict[str, _T]:
        """Return all registered instances of this class type."""
        meta = cast(SingletonRegistryMeta, cls)
        return cast("dict[str, _T]", dict(meta._registries.get(cls, {})))
