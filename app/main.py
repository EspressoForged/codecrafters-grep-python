import sys

# import pyparsing - available if you need it!
# import lark - available if you need it!


def match_pattern(input_line, pattern):
    if pattern == r"\d":
        for char in input_line:
            if char.isdigit():
                return True
        return False
    elif pattern == r"\w":
        for char in input_line:
            if char.isalnum() or char == '_':
                return True
        return False
    elif pattern.startswith('[^') and pattern.endswith(']') and len(pattern) > 3:
        # Extract characters to be negated from between '[^' and ']'
        negated_chars = pattern[2:-1]
        for char in input_line:
            # Match if the character is NOT in the negated set
            if char not in negated_chars:
                return True
        return False
    elif pattern.startswith('[') and pattern.endswith(']') and len(pattern) > 2:
        # Extract the characters to match from between the brackets
        positive_chars = pattern[1:-1]
        for char in input_line:
            if char in positive_chars:
                return True
        return False
    elif len(pattern) == 1:
        return pattern in input_line
    else:
        raise RuntimeError(f"Unhandled pattern: {pattern}")


def main():
    pattern = sys.argv[2]
    input_line = sys.stdin.read()

    if sys.argv[1] != "-E":
        print("Expected first argument to be '-E'")
        exit(1)

    # You can use print statements as follows for debugging, they'll be visible when running tests.
    print(f"Logs: Running with pattern '{pattern}' on input '{input_line}'", file=sys.stderr)

    if match_pattern(input_line, pattern):
        exit(0)
    else:
        exit(1)


if __name__ == "__main__":
    main()