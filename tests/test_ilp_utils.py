import numpy as np
import pytest


def test_format_ilp_2d_array_basic():
    from ilp_utils import format_ilp_2d_array

    data = [[1.0, 2.0], [3.0, 4.0]]
    result = format_ilp_2d_array(data)
    assert isinstance(result, np.ndarray)
    assert result.tolist() == data


def test_format_ilp_2d_array_empty():
    from ilp_utils import format_ilp_2d_array

    assert format_ilp_2d_array([]).shape == (0, 0)
    assert format_ilp_2d_array([[], []]).tolist() == [[], []]


def test_format_ilp_2d_array_precision():
    from ilp_utils import format_ilp_2d_array

    data = [[1.123456789]]
    # Ensure we don't lose precision arbitrarily, though standard float repr is usually fine
    result = format_ilp_2d_array(data)
    assert result[0][0] == pytest.approx(1.123456789)
