import numpy as np


def format_ilp_2d_array(data: list[list[float]]) -> np.ndarray:
    """
    Normalizes a 2D list of floats into a NumPy array for QuestDB ILP arrays.
    """
    if not data:
        return np.empty((0, 0), dtype=float)
    return np.asarray(data, dtype=float)
