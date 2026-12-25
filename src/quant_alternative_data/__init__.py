"""Research modules for a source checkout."""
from pathlib import Path

# Resolve pre-reorganization imports and -m commands only after canonical modules.
__path__.append(str(Path(__file__).with_name("_compat")))


def _redirect(name, target):
    """Forward an old import to the same module object, or run its old -m command."""
    from importlib import import_module
    from runpy import run_module
    import sys

    module = f"{__name__}.{target}"
    if name == "__main__":
        run_module(module, run_name="__main__")
    else:
        sys.modules[name] = import_module(module)
