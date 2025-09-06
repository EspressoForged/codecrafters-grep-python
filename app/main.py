import sys

# Define character sets explicitly to avoid using high-level string methods.
DIGITS = "0123456789"
WORD_CHARS = "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789_"


def _get_token_len(pattern):
    """
    Calculates the length of the first logical token in a pattern string.
    This does not parse quantifiers, only the matchable unit.
    e.g., r'\d' is 2, '[abc]' is 5, 'a' is 1.
    """
    if not pattern:
        return 0
    if pattern.startswith(r"\d") or pattern.startswith(r"\w"):
        return 2
    elif pattern.startswith("[^"):
        end_index = pattern.find(']')
        return end_index + 1 if end_index != -1 else 1
    elif pattern.startswith("["):
        end_index = pattern.find(']')
        return end_index + 1 if end_index != -1 else 1
    else:  # Literal character or '.'
        return 1


def _match_one(pattern, text):
    """
    Attempts to match the first token of a pattern against the first character of text.
    Returns a boolean indicating if a match was found.
    """
    if not text:
        return False

    first_char = text[0]
    token_len = _get_token_len(pattern)
    token = pattern[:token_len]

    if token.startswith(r"\d"):
        return first_char in DIGITS
    elif token.startswith(r"\w"):
        return first_char in WORD_CHARS
    elif token == ".":
        return True
    elif token.startswith("[^"):
        if token_len == 1: return token[0] == first_char
        negated_chars = token[2:-1]
        return first_char not in negated_chars
    elif token.startswith("["):
        if token_len == 1: return token[0] == first_char
        positive_chars = token[1:-1]
        return first_char in positive_chars
    else:  # Literal character
        return token[0] == first_char


def _match_here(pattern, text):
    """
    Recursively tries to match the pattern at the very beginning of the text.
    """
    if not pattern:
        return True
    if pattern == '$':
        return not text

    p1_len = _get_token_len(pattern)
    token = pattern[:p1_len]
    
    is_plus_quantifier = len(pattern) > p1_len and pattern[p1_len] == '+'
    is_optional_quantifier = len(pattern) > p1_len and pattern[p1_len] == '?'

    if is_optional_quantifier:
        rest_of_pattern = pattern[p1_len + 1:]
        if _match_one(token, text) and _match_here(rest_of_pattern, text[1:]):
            return True
        else:
            return _match_here(rest_of_pattern, text)
    
    elif is_plus_quantifier:
        if _match_one(token, text):
            rest_of_pattern = pattern[p1_len + 1:]
            return _match_here(pattern, text[1:]) or _match_here(rest_of_pattern, text[1:])
        else:
            return False
            
    else: # No quantifier
        if _match_one(token, text):
            return _match_here(pattern[p1_len:], text[1:])
        else:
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