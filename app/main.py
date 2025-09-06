import sys

# Define character sets explicitly
DIGITS = "0123456789"
WORD_CHARS = "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789_"


def find_matching_paren(s, start_index=0):
    """Finds the matching parenthesis for the one at start_index."""
    if s[start_index] != '(':
        return -1
    depth = 1
    for i in range(start_index + 1, len(s)):
        if s[i] == '(':
            depth += 1
        elif s[i] == ')':
            depth -= 1
        if depth == 0:
            return i
    return -1


def split_alternation(pattern):
    """Splits a pattern by the top-level | alternator."""
    parts = []
    depth = 0
    last_split = 0
    for i, char in enumerate(pattern):
        if char == '(':
            depth += 1
        elif char == ')':
            depth -= 1
        elif char == '|' and depth == 0:
            parts.append(pattern[last_split:i])
            last_split = i + 1
    parts.append(pattern[last_split:])
    return parts


def match_recursive(pattern, text):
    """
    The core matching engine. Tries to match a pattern at the start of the text.
    Returns a set of all possible remaining text suffixes after a match.
    An empty set indicates failure.
    """
    # Base Case 1: Alternation (highest precedence)
    parts = split_alternation(pattern)
    if len(parts) > 1:
        all_suffixes = set()
        for p in parts:
            all_suffixes.update(match_recursive(p, text))
        return all_suffixes

    # Base Case 2: Successful match of the whole pattern
    if not pattern:
        return {text}

    # Base Case 3: End-of-string anchor
    if pattern == '$':
        return {text} if not text else set()

    # --- Handle a sequence of (Token + Quantifier) followed by the rest of the pattern ---

    # Step 1: Parse the first logical token (e.g., 'a', '\d', '[abc]', '(cat|dog)')
    if pattern.startswith('('):
        end_paren = find_matching_paren(pattern)
        if end_paren != -1:
            token_len = end_paren + 1
            token = pattern[:token_len]
        else: # Malformed, treat as literal '('
            token_len = 1
            token = pattern[0]
    elif pattern.startswith(r"\d") or pattern.startswith(r"\w"):
        token_len = 2
        token = pattern[:2]
    elif pattern.startswith("["):
        end_index = pattern.find(']')
        token_len = end_index + 1 if end_index != -1 else 1
        token = pattern[:token_len]
    else: # Literals and '.'
        token_len = 1
        token = pattern[0]

    # Step 2: Parse an optional quantifier
    quantifier = None
    if len(pattern) > token_len and pattern[token_len] in "?+":
        quantifier = pattern[token_len]
        rest_of_pattern = pattern[token_len + 1:]
    else:
        rest_of_pattern = pattern[token_len:]

    # Step 3: Apply matching logic based on quantifier
    if quantifier == '?':
        # Path 1 (zero match): Match the rest of the pattern against the current text.
        suffixes_from_zero_match = match_recursive(rest_of_pattern, text)
        # Path 2 (one match): Match the token once, then match the rest.
        suffixes_from_one_match = set()
        for s in match_token(token, text):
            suffixes_from_one_match.update(match_recursive(rest_of_pattern, s))
        return suffixes_from_one_match.union(suffixes_from_zero_match)

    elif quantifier == '+':
        # Must match the token at least once.
        suffixes = set()
        # Find all the ways to match the first occurrence of the token.
        initial_matches = match_token(token, text)
        for s in initial_matches:
            # Now, for each successful first match, we can either:
            # 1. Stop matching the token and match the rest of the pattern (`p*` part is done).
            suffixes.update(match_recursive(rest_of_pattern, s))
            # 2. Greedily match the `p+` pattern again (`p*` part continues).
            suffixes.update(match_recursive(pattern, s))
        return suffixes
    
    else: # No quantifier
        final_suffixes = set()
        # Match the token once, and for each way it matches, match the rest.
        for s in match_token(token, text):
            final_suffixes.update(match_recursive(rest_of_pattern, s))
        return final_suffixes


def match_token(token, text):
    """
    Matches a single, non-quantified token at the beginning of the text.
    Returns a set of possible remaining suffixes (usually 0 or 1).
    """
    # Group token: recursively match the inner content.
    if token.startswith('('):
        return match_recursive(token[1:-1], text)

    # Simple tokens (consume one character)
    if not text:
        return set()
    
    char = text[0]
    suffix = text[1:]
    
    if token == r"\d":
        return {suffix} if char in DIGITS else set()
    elif token == r"\w":
        return {suffix} if char in WORD_CHARS else set()
    elif token == ".":
        return {suffix}
    elif token.startswith("[^"):
        return {suffix} if char not in token[2:-1] else set()
    elif token.startswith("["):
        return {suffix} if char in token[1:-1] else set()
    else: # Literal
        return {suffix} if char == token else set()


def match_pattern(input_line, pattern):
    """
    Main entry point. Handles the ^ anchor and iterates through the input string
    to find a match for the given pattern anywhere.
    """
    if pattern.startswith('^'):
        # Anchored match: check the result set from the beginning of the line.
        # A match is successful if the set is not empty.
        # A `$` at the end is handled inside `match_recursive`.
        return bool(match_recursive(pattern[1:], input_line))
    else:
        # Unanchored match: try to match starting from every position.
        for i in range(len(input_line) + 1):
            if bool(match_recursive(pattern, input_line[i:])):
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