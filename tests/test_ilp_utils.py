import pytest
# Placeholder for the module we will implement
# from ilp_utils import format_ilp_2d_array

def test_format_ilp_2d_array_basic():
    from ilp_utils import format_ilp_2d_array
    
    data = [[1.0, 2.0], [3.0, 4.0]]
    # QuestDB often expects arrays as string literals in ILP if not natively typed
    # We will implement it to return a string representation that we will inject.
    # For now, let's assume standard string representation is our goal
    # or potentially a specific format if we find documentation. 
    # Let's target a clean string format: "[[1.0,2.0],[3.0,4.0]]" (no spaces)
    
    result = format_ilp_2d_array(data)
    assert result == "[[1.0,2.0],[3.0,4.0]]"

def test_format_ilp_2d_array_empty():
    from ilp_utils import format_ilp_2d_array
    assert format_ilp_2d_array([]) == "[]"
    assert format_ilp_2d_array([[], []]) == "[[],[]]"

def test_format_ilp_2d_array_precision():
    from ilp_utils import format_ilp_2d_array
    data = [[1.123456789]]
    # Ensure we don't lose precision arbitrarily, though standard float repr is usually fine
    result = format_ilp_2d_array(data)
    assert "1.123456789" in result
