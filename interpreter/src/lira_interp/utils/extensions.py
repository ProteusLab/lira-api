import sys
from typing import ClassVar, get_origin


def _is_classvar(annotation, owner):
    if isinstance(annotation, str):
        name = annotation.strip("'\"").partition("[")[0].strip()
        if name in ("ClassVar", "typing.ClassVar"):
            return True
        parts = name.split(".")
        module = sys.modules.get(owner.__module__)
        annotation = vars(module).get(parts[0]) if module is not None else None
        for part in parts[1:]:
            annotation = getattr(annotation, part, None)
    return annotation is ClassVar or get_origin(annotation) is ClassVar


def _requirements(cls, kind: str):
    if "verify" in vars(cls):
        raise TypeError(f"{cls.__name__} already defines verify")
    fields = {}
    for base in reversed(cls.__mro__):
        fields.update((name, (annotation, base))
                      for name, annotation in getattr(base, "__annotations__", {}).items())
    required = tuple(name for name, (annotation, owner) in fields.items()
                     if not name.startswith("_") and not _is_classvar(annotation, owner))

    def verify(value):
        missing = [name for name in required if not hasattr(value, name)]
        if missing:
            raise AttributeError(f"{kind} requires {', '.join(missing)} ({cls.__name__})")

    cls.verify = staticmethod(verify)
    return cls


def context_requirements(cls):
    """Generate verify(context) from annotated fields, without recursive type checks."""
    return _requirements(cls, "context")


def state_requirements(cls):
    """Generate verify(state) from annotated fields, without recursive type checks."""
    return _requirements(cls, "state")
