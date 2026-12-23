"""Bounded decoder for explicit B2 byte-run recipes; not a format detector."""

MAX_OUTPUT_SIZE = 16 * 1024 * 1024


def decode_b2(stream: bytes, expected_size: int) -> bytes:
    """Decode literals, B2 00 escapes, B2 NN VV runs and a final B2 01."""
    if type(expected_size) is not int or not 0 <= expected_size <= MAX_OUTPUT_SIZE:
        raise ValueError(f"expected_size must be an integer from 0 to {MAX_OUTPUT_SIZE}")

    output = bytearray()
    position = 0
    while position < len(stream):
        value = stream[position]
        position += 1
        count = 1
        if value == 0xB2:
            if position == len(stream):
                raise ValueError("truncated B2 marker")
            operation = stream[position]
            position += 1
            if operation == 1:
                if position != len(stream):
                    raise ValueError("trailing bytes after B2 terminator")
                if len(output) != expected_size:
                    raise ValueError(f"decoded {len(output)} bytes, expected {expected_size}")
                return bytes(output)
            if operation >= 2:
                if position == len(stream):
                    raise ValueError("truncated B2 run")
                count = operation
                value = stream[position]
                position += 1
        if len(output) + count > expected_size:
            raise ValueError("decoded data exceeds expected_size")
        if count == 1:
            output.append(value)
        else:
            output.extend(bytes([value]) * count)

    raise ValueError("missing B2 terminator")
