"""Shared comparisons for independent offline readers and list audits."""

from hashlib import sha256
from math import isclose


def signature(lines):
    return sha256("".join(s + "\n" for s in sorted(lines)).encode("utf-8")).hexdigest()


def canonical(w):
    return f"{w.numerator}/{w.denominator}"


def verify(expected, actual, *, tolerance=1e-9):
    """Check the entire audit, comparing only real-valued metrics with tolerance."""
    if type(expected) is dict and type(actual) is dict and expected.keys() == actual.keys():
        for key, val in expected.items():
            verify(val, actual[key], tolerance=tolerance)
    elif type(expected) is list and type(actual) is list and len(expected) == len(actual):
        for val, other in zip(expected, actual, strict=True):
            verify(val, other, tolerance=tolerance)
    elif type(expected) is float and type(actual) in (int, float):
        if not isclose(expected, actual, rel_tol=0, abs_tol=tolerance):
            raise ValueError("Independent calculations disagree")
    elif type(expected) != type(actual) or expected != actual:
        raise ValueError("Independent counts, schema or membership differ")
