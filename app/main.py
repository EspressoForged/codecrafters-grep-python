import sys
import os

# Define character sets explicitly
DIGITS = "0123456789"
WORD_CHARS = "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789_"


def preprocess_pattern(pattern):
    """
    Scans the pattern to count capturing groups and map their start indices.
    """
    group_map = {}
    group_counter = 1
    i = 0
    while i < len(pattern):
        if pattern[i] == '(':
            group_map[i] = group_counter
            group_counter += 1
        elif pattern[i] == '[':
            end_index = pattern.find(']', i)
            if end_index != -1:
                i = end_index
        i += 1
    return group_counter - 1, group_map


def find_matching_paren(s, start_index=0):
    if s[start_index] != '(': return -1
    depth = 1
    for i in range(start_index + 1, len(s)):
        if s[i] == '(': depth += 1
        elif s[i] == ')': depth -= 1
        if depth == 0: return i
    return -1


def split_alternation(pattern):
    parts = []
    depth = 0
    last_split = 0
    for i, char in enumerate(pattern):
        if char == '(': depth += 1
        elif char == ')': depth -= 1
        elif char == '|' and depth == 0:
            parts.append(pattern[last_split:i])
            last_split = i + 1
    parts.append(pattern[last_split:])
    return parts


def match_recursive(pattern, text, captures, group_map, pattern_offset=0):
    """
    The core stateful matching engine.
    Returns a set of tuples: {(remaining_text, captures_tuple)}.
    """
    if not pattern:
        return {(text, captures)}

    parts = split_alternation(pattern)
    if len(parts) > 1:
        all_suffixes = set()
        part_start = 0
        for p in parts:
            all_suffixes.update(match_recursive(p, text, captures, group_map, pattern_offset + part_start))
            part_start += len(p) + 1 # +1 for the '|'
        return all_suffixes

    if pattern == '$':
        return {(text, captures)} if not text else set()

    token_start_index = pattern_offset
    if pattern.startswith('('):
        end_paren = find_matching_paren(pattern)
        token_len = end_paren + 1 if end_paren != -1 else 1
    elif pattern.startswith('\\') and len(pattern) > 1 and pattern[1] in 'dw':
        token_len = 2
    elif pattern.startswith('\\') and len(pattern) > 1 and pattern[1].isdigit():
        token_len = 2
    elif pattern.startswith('['):
        end_index = pattern.find(']')
        token_len = end_index + 1 if end_index != -1 else 1
    else:
        token_len = 1
    token = pattern[:token_len]

    quantifier = None
    if len(pattern) > token_len and pattern[token_len] in "?+":
        quantifier = pattern[token_len]
        rest_of_pattern = pattern[token_len + 1:]
        rest_offset = pattern_offset + token_len + 1
    else:
        rest_of_pattern = pattern[token_len:]
        rest_offset = pattern_offset + token_len

    if quantifier == '?':
        one_match_results = set()
        for s, c in match_token(token, text, captures, group_map, token_start_index):
            one_match_results.update(match_recursive(rest_of_pattern, s, c, group_map, rest_offset))
        zero_match_results = match_recursive(rest_of_pattern, text, captures, group_map, rest_offset)
        return one_match_results.union(zero_match_results)

    elif quantifier == '+':
        results = set()
        initial_matches = match_token(token, text, captures, group_map, token_start_index)
        for s, c in initial_matches:
            results.update(match_recursive(rest_of_pattern, s, c, group_map, rest_offset))
            results.update(match_recursive(pattern, s, c, group_map, pattern_offset))
        return results
    
    else: # No quantifier
        results = set()
        for s, c in match_token(token, text, captures, group_map, token_start_index):
            results.update(match_recursive(rest_of_pattern, s, c, group_map, rest_offset))
        return results


def match_token(token, text, captures, group_map, token_start_index):
    """
    Matches a single, non-quantified token.
    Returns a set of {(suffix, new_captures)}.
    """
    if token.startswith('('):
        group_number = group_map[token_start_index]
        inner_pattern = token[1:-1]
        inner_results = match_recursive(inner_pattern, text, captures, group_map, token_start_index + 1)
        final_results = set()
        for suffix, intermediate_captures in inner_results:
            captured_string = text[:len(text) - len(suffix)]
            captures_list = list(intermediate_captures)
            captures_list[group_number] = captured_string
            final_results.add((suffix, tuple(captures_list)))
        return final_results
    
    if token.startswith('\\') and token[1].isdigit():
        group_num = int(token[1])
        if group_num < len(captures) and captures[group_num] is not None:
            captured_text = captures[group_num]
            if text.startswith(captured_text):
                return {(text[len(captured_text):], captures)}
        return set()

    if not text: return set()
    char, suffix = text[0], text[1:]
    
    if token == r"\d": return {(suffix, captures)} if char in DIGITS else set()
    elif token == r"\w": return {(suffix, captures)} if char in WORD_CHARS else set()
    elif token == ".": return {(suffix, captures)}
    elif token.startswith("[^"): return {(suffix, captures)} if len(token) > 3 and char not in token[2:-1] else set()
    elif token.startswith("["): return {(suffix, captures)} if len(token) > 2 and char in token[1:-1] else set()
    else: return {(suffix, captures)} if char == token else set()


def match_pattern(input_line, pattern):
    num_groups, group_map = preprocess_pattern(pattern)
    initial_captures = (None,) * (num_groups + 1)

    if pattern.startswith('^'):
        results = match_recursive(pattern[1:], input_line, initial_captures, group_map, 1)
        return bool(results)
    else:
        for i in range(len(input_line) + 1):
            if match_recursive(pattern, input_line[i:], initial_captures, group_map):
                return True
    return False


def main():
    args = sys.argv[1:]

    is_recursive = "-r" in args
    if is_recursive:
        args.remove("-r")

    try:
        e_index = args.index("-E")
        pattern = args[e_index + 1]
        del args[e_index : e_index + 2]
    except (ValueError, IndexError):
        print("Usage: -E <pattern> is required", file=sys.stderr)
        exit(2)

    paths_to_search = args
    found_any_match = False

    if is_recursive:
        directory = paths_to_search[0]
        for dirpath, _, filenames in os.walk(directory):
            for filename in sorted(filenames):
                filepath = os.path.join(dirpath, filename)
                try:
                    with open(filepath, 'r', errors='ignore') as f:
                        for line in f:
                            line_content = line.rstrip('\n')
                            if match_pattern(line_content, pattern):
                                print(f"{filepath}:{line_content}")
                                found_any_match = True
                except OSError:
                    pass
    elif paths_to_search:
        print_prefix = len(paths_to_search) > 1
        for path in paths_to_search:
            if not os.path.exists(path):
                print(f"grep: {path}: No such file or directory", file=sys.stderr)
                continue
            if os.path.isdir(path):
                print(f"grep: {path}: Is a directory", file=sys.stderr)
                continue
            
            try:
                with open(path, 'r', errors='ignore') as f:
                    for line in f:
                        line_content = line.rstrip('\n')
                        if match_pattern(line_content, pattern):
                            if print_prefix:
                                print(f"{path}:{line_content}")
                            else:
                                print(line_content)
                            found_any_match = True
            except OSError as e:
                print(f"grep: {path}: {e.strerror}", file=sys.stderr)
    else:
        for line in sys.stdin:
            line_content = line.rstrip('\n')
            if match_pattern(line_content, pattern):
                print(line_content)
                found_any_match = True

    if found_any_match:
        exit(0)
    else:
        exit(1)


if __name__ == "__main__":
    main()