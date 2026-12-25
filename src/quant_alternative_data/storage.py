"""Keep output outside checkouts, including linked worktrees."""
from pathlib import Path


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
