"""Keep output outside checkouts, including linked worktrees."""
from pathlib import Path


def outside(path):
    """Use a canonical local path outside the source checkout for private study files."""
    resolved = path.resolve()
    if path.absolute() != resolved or any(git_marker(p) for p in (resolved, *resolved.parents)):
        raise ValueError("Use a canonical path outside any checkout")
    return resolved


def git_marker(parent):
    marker = parent / ".git"
    if marker.is_symlink():
        return True
    if not marker.exists():
        return False
    # A home-directory placeholder has no Git metadata. Do not exempt other
    # empty markers, gitfiles, symlinks or a real home dotfiles checkout.
    return not (parent == Path.home().resolve() and marker.is_dir()
                and not any(marker.iterdir()))
