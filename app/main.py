import sys

# import pyparsing - available if you need it!
# import lark - available if you need it!


def _match_one(pattern, text):
    """
    Attempts to match the first token of a pattern against the first character of text.

    Returns a tuple: (match_found, length_of_pattern_token).
    - match_found: Boolean indicating if the first character of text matched.
    - length_of_pattern_token: How many characters to advance in the pattern string.
    """
    if not text:
        return False, 0

    first_char = text[0]

    if pattern.startswith(r"\d"):
        return first_char.isdigit(), 2
    elif pattern.startswith(r"\w"):
        return (first_char.isalnum() or first_char == '_'), 2
    elif pattern.startswith("[^"):
        # Find the closing bracket to correctly parse the token
        end_index = pattern.find(']')
        if end_index != -1:
            negated_chars = pattern[2:end_index]
            return first_char not in negated_chars, end_index + 1
        # Fallback for malformed pattern (e.g., "[^a") - treat as literal
        return pattern[0] == first_char, 1
    elif pattern.startswith("["):
        end_index = pattern.find(']')
        if end_index != -1:
            positive_chars = pattern[1:end_index]
            return first_char in positive_chars, end_index + 1
        # Fallback for malformed pattern (e.g., "[a") - treat as literal
        return pattern[0] == first_char, 1
    else:  # Literal character
        return pattern[0] == first_char, 1


def _match_here(pattern, text):
    """
    Recursively tries to match the pattern at the very beginning of the text.
    """
    # If the pattern is empty, we have successfully matched everything.
    if not pattern:
        return True

    # Try to match the first token of the pattern with the first char of the text.
    match_found, token_len = _match_one(pattern, text)

    # If it's a match, we proceed by trying to match the rest of the pattern
    # with the rest of the text.
    if match_found:
        return _match_here(pattern[token_len:], text[1:])

    return False


def match_pattern(input_line, pattern):
    """
    The main matching function. It iterates through the input_line,
    attempting to find a substring that matches the entire pattern.
    """
    # An empty pattern is considered a match.
    if not pattern:
        return True

    # Try to start an anchored match from each possible position in the input.
    for i in range(len(input_line)):
        if _match_here(pattern, input_line[i:]):
            return True
    
    return False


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