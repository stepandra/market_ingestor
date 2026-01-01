import orjson

def format_ilp_2d_array(data: list[list[float]]) -> str:
    """
    Serializes a 2D list of floats into a string format suitable for ILP injection
    (assuming string column type for arrays or specific parsing on DB side).
    Using orjson for performance.
    """
    # orjson.dumps returns bytes, we need string.
    # We strip spaces to be compact.
    return orjson.dumps(data).decode('utf-8')
