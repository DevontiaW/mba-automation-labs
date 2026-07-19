"""Variability: the coefficient of variation and the algebra of combining
independent random variables. Shared by inventory.py (demand and lead-time
uncertainty) and queueing.py (arrival and service variability), so it lives
on its own instead of being duplicated in both.

Two facts do all the work in this chapter, and they are easy to mix up
(mixing them up is exactly the translation mistake recorded in
BUILD_NOTES_for-essay.md):

1. Variances of independent random variables add: Var(X+Y) = Var(X)+Var(Y).
   Standard deviations do NOT add; they add in quadrature:
   sigma(X+Y) = sqrt(sigma_X^2 + sigma_Y^2).
2. For n IDENTICAL independent random variables, the SUM's absolute std
   dev grows as sqrt(n) (more units, more absolute variability), while the
   SUM's coefficient of variation SHRINKS as 1/sqrt(n) (relatively more
   predictable). Both are true at once; they answer different questions.
   Pooling capacity across n identical, independent demand streams makes
   the aggregate more predictable in relative terms even though it is
   larger and more variable in absolute terms.
"""

import math


def coefficient_of_variation(mean: float, std_dev: float) -> float:
    """CV = sigma / mu."""
    if mean <= 0:
        raise ValueError(f"mean must be positive, got {mean}")
    if std_dev < 0:
        raise ValueError(f"std_dev cannot be negative, got {std_dev}")
    return std_dev / mean


def std_dev_from_cv(cv: float, mean: float) -> float:
    """sigma = CV x mu: the inverse of coefficient_of_variation, useful
    when a demand stream is characterized by its mean and a CV rather than
    a directly observed std dev."""
    if cv < 0:
        raise ValueError(f"cv cannot be negative, got {cv}")
    if mean <= 0:
        raise ValueError(f"mean must be positive, got {mean}")
    return cv * mean


def combined_std_dev_independent(std_devs: list) -> float:
    """sigma(sum) = sqrt(sum of variances), for any set of independent
    random variables (they need not be identical)."""
    if not std_devs:
        raise ValueError("std_devs cannot be empty")
    if any(s < 0 for s in std_devs):
        raise ValueError("std devs cannot be negative")
    return math.sqrt(sum(s * s for s in std_devs))


def pooled_std_dev_identical(std_dev_each: float, n: int) -> float:
    """The SUM of n identical, independent random variables (each with std
    dev std_dev_each) has std dev sqrt(n) x std_dev_each. Absolute
    variability of the aggregate goes UP with n; see pooled_cv for why the
    aggregate is nonetheless relatively more predictable."""
    if std_dev_each < 0:
        raise ValueError(f"std_dev_each cannot be negative, got {std_dev_each}")
    if n < 1:
        raise ValueError(f"n must be at least 1, got {n}")
    return math.sqrt(n) * std_dev_each


def pooled_cv(cv_each: float, n: int) -> float:
    """The portfolio effect: n identical independent streams, each with
    coefficient of variation cv_each, combine into an aggregate whose CV is
    cv_each / sqrt(n). This is the "statistical economies of scale" result:
    aggregate demand is relatively more predictable than any one stream,
    even though its absolute standard deviation is larger, not smaller."""
    if cv_each < 0:
        raise ValueError(f"cv_each cannot be negative, got {cv_each}")
    if n < 1:
        raise ValueError(f"n must be at least 1, got {n}")
    return cv_each / math.sqrt(n)
