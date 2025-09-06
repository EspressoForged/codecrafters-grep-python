import sys

# Define character sets explicitly to avoid using high-level string methods.
DIGITS = "0123456789"
WORD_CHARS = "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789_"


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
        return first_char in DIGITS, 2
    elif pattern.startswith(r"\w"):
        return first_char in WORD_CHARS, 2
    elif pattern.startswith("[^"):
        end_index = pattern.find(']')
        if end_index != -1:
            negated_chars = pattern[2:end_index]
            return first_char not in negated_chars, end_index + 1
        return pattern[0] == first_char, 1
    elif pattern.startswith("["):
        end_index = pattern.find(']')
        if end_index != -1:
            positive_chars = pattern[1:end_index]
            return first_char in positive_chars, end_index + 1
        return pattern[0] == first_char, 1
    else:  # Literal character
        return pattern[0] == first_char, 1


def _match_here(pattern, text):
    """
    Recursively tries to match the pattern at the very beginning of the text.
    """
    # If the remaining pattern is '$', succeed only if the text is also empty.
    if pattern == '$':
        return not text

    # If the pattern is empty, we have successfully matched everything.
    if not pattern:
        return True

    match_found, token_len = _match_one(pattern, text)

    if match_found:
        return _match_here(pattern[token_len:], text[1:])

    return False


def match_pattern(input_line, pattern):
    """
    The main matching function. It handles the ^ anchor or iterates through the
    input_line to find a substring that matches the entire pattern.
    """
    if pattern.startswith('^'):
        return _match_here(pattern[1:], input_line)
    else:
        if not pattern:
            return True

        for i in range(len(input_line) + 1):
            if _match_here(pattern, input_line[i:]):
                return True
    
    return False


def main():
    pattern = sys.argv[2]
    input_line = sys.stdin.read()

    if sys.argv[1] != "-E":
        print("Expected first argument to be '-E'")
        exit(1)

    print(f"Logs: Running with pattern '{pattern}' on input '{input_line}'", file=sys.stderr)

    if match_pattern(input_line, pattern):
        exit(0)
    else:
        exit(1)


if __name__ == "__main__":
    main()