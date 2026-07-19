"""Tests for operations_primitives.variability: the pooling example shared
by the O05/O08 notebooks, locked in as the library's ground truth."""

import math

import pytest

from operations_primitives.variability import (
    coefficient_of_variation,
    combined_std_dev_independent,
    pooled_cv,
    pooled_std_dev_identical,
    std_dev_from_cv,
)

# Three regional workshops, identical and independent weekly demand.
MU_EACH = 40.0
SIGMA_EACH = 14.0
N_WORKSHOPS = 3


class TestCoefficientOfVariation:
    def test_cv(self):
        assert coefficient_of_variation(MU_EACH, SIGMA_EACH) == pytest.approx(0.35)

    def test_inverse(self):
        cv = coefficient_of_variation(MU_EACH, SIGMA_EACH)
        assert std_dev_from_cv(cv, MU_EACH) == pytest.approx(SIGMA_EACH)

    def test_nonpositive_mean_rejected(self):
        with pytest.raises(ValueError, match="mean"):
            coefficient_of_variation(0, 5)

    def test_negative_std_dev_rejected(self):
        with pytest.raises(ValueError, match="std_dev"):
            coefficient_of_variation(10, -1)


class TestCombinedStdDevIndependent:
    def test_two_different_sources(self):
        # sigma(X+Y) = sqrt(3^2 + 4^2) = 5, the textbook 3-4-5 case.
        assert combined_std_dev_independent([3, 4]) == pytest.approx(5.0)

    def test_empty_rejected(self):
        with pytest.raises(ValueError, match="cannot be empty"):
            combined_std_dev_independent([])

    def test_negative_rejected(self):
        with pytest.raises(ValueError, match="cannot be negative"):
            combined_std_dev_independent([3, -1])


class TestPooling:
    def test_pooled_std_dev_grows_as_sqrt_n(self):
        combined_sigma = pooled_std_dev_identical(SIGMA_EACH, N_WORKSHOPS)
        assert combined_sigma == pytest.approx(math.sqrt(3) * 14.0)
        assert combined_sigma > SIGMA_EACH  # absolute variability of the SUM grows

    def test_pooled_cv_shrinks(self):
        cv_each = coefficient_of_variation(MU_EACH, SIGMA_EACH)
        combined_cv = pooled_cv(cv_each, N_WORKSHOPS)
        assert combined_cv == pytest.approx(0.35 / math.sqrt(3))
        assert combined_cv < cv_each  # relative variability of the SUM shrinks

    def test_pooled_cv_matches_direct_computation(self):
        # Cross-check: combined sigma / combined mean must equal pooled_cv,
        # even though "pooled" moved sigma up and CV down at the same time.
        cv_each = coefficient_of_variation(MU_EACH, SIGMA_EACH)
        combined_mean = N_WORKSHOPS * MU_EACH
        combined_sigma = pooled_std_dev_identical(SIGMA_EACH, N_WORKSHOPS)
        assert combined_sigma / combined_mean == pytest.approx(pooled_cv(cv_each, N_WORKSHOPS))

    def test_n_must_be_at_least_one(self):
        with pytest.raises(ValueError, match="n must be at least 1"):
            pooled_cv(0.3, 0)

    def test_negative_cv_rejected(self):
        with pytest.raises(ValueError, match="cannot be negative"):
            pooled_cv(-0.1, 3)
