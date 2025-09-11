#!/usr/bin/env python3
"""
A custom implementation of a grep-like tool with a basic regex engine.

This script is designed to replicate some of the functionality of the `grep`
command-line utility, including searching files for lines that match a given
pattern.

**Important Design Constraint:** This implementation intentionally avoids using
Python's built-in `re` module. The pattern matching logic is built from scratch
to fulfill the specific CodeCrafters project requirement.
"""

import sys
import os
import argparse

# Define character sets explicitly
DIGITS = "0123456789"
WORD_CHARS = "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789_"


class RegexEngine:
    """
    A simple regex engine that supports a subset of regex features.

    This class encapsulates the state and logic for parsing a pattern and
    matching it against text.
    """
    def __init__(self, pattern):
        self.pattern = pattern
        self.num_groups, self.group_map = self._preprocess_pattern(pattern)

    def _preprocess_pattern(self, pattern):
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
                # Skip character sets to avoid misinterpreting brackets
                end_index = pattern.find(']', i)
                if end_index != -1:
                    i = end_index
            i += 1
        return group_counter - 1, group_map

    @staticmethod
    def _find_matching_paren(s, start_index=0):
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

    @staticmethod
    def _split_alternation(pattern):
        """Splits a pattern by the top-level alternation operator '|'."""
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

    def _match_recursive(self, pattern, text, captures, pattern_offset=0):
        """
        The core stateful matching engine.
        Returns a set of tuples: {(remaining_text, captures_tuple)}.
        """
        if not pattern:
            return {(text, captures)}

        # Handle alternation
        parts = self._split_alternation(pattern)
        if len(parts) > 1:
            all_suffixes = set()
            part_start = 0
            for p in parts:
                suffixes = self._match_recursive(
                    p, text, captures, pattern_offset + part_start
                )
                all_suffixes.update(suffixes)
                part_start += len(p) + 1  # +1 for the '|'
            return all_suffixes

        if pattern == '$':
            return {(text, captures)} if not text else set()

        # Tokenize the start of the pattern
        token_start_index = pattern_offset
        if pattern.startswith('('):
            end_paren = self._find_matching_paren(pattern)
            token_len = end_paren + 1 if end_paren != -1 else 1
        elif pattern.startswith('\\') and len(pattern) > 1:
            token_len = 2
        elif pattern.startswith('['):
            end_index = pattern.find(']')
            token_len = end_index + 1 if end_index != -1 else 1
        else:
            token_len = 1
        token = pattern[:token_len]

        # Handle quantifiers
        quantifier = None
        if len(pattern) > token_len and pattern[token_len] in "?+":
            quantifier = pattern[token_len]
            rest_of_pattern = pattern[token_len + 1:]
            rest_offset = pattern_offset + token_len + 1
        else:
            rest_of_pattern = pattern[token_len:]
            rest_offset = pattern_offset + token_len

        if quantifier == '?':
            one_match = self._match_token(token, text, captures, token_start_index)
            one_match_results = set()
            for s, c in one_match:
                one_match_results.update(self._match_recursive(
                    rest_of_pattern, s, c, rest_offset
                ))
            zero_match_results = self._match_recursive(
                rest_of_pattern, text, captures, rest_offset
            )
            return one_match_results.union(zero_match_results)

        if quantifier == '+':
            results = set()
            initial_matches = self._match_token(token, text, captures, token_start_index)
            for s, c in initial_matches:
                # Match the rest of the pattern after one or more token matches
                results.update(self._match_recursive(
                    rest_of_pattern, s, c, rest_offset
                ))
                # Continue matching the same token greedily
                results.update(self._match_recursive(pattern, s, c, pattern_offset))
            return results

        # No quantifier
        results = set()
        for s, c in self._match_token(token, text, captures, token_start_index):
            results.update(self._match_recursive(rest_of_pattern, s, c, rest_offset))
        return results

    def _match_token(self, token, text, captures, token_start_index):
        """
        Matches a single, non-quantified token.
        Returns a set of {(suffix, new_captures)}.
        """
        if token.startswith('('):
            group_number = self.group_map[token_start_index]
            inner_pattern = token[1:-1]
            # Recursively match the inner pattern
            inner_results = self._match_recursive(
                inner_pattern, text, captures, token_start_index + 1
            )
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

        if not text:
            return set()
        
        char, suffix = text[0], text[1:]
        
        if token == r"\d":
            return {(suffix, captures)} if char in DIGITS else set()
        if token == r"\w":
            return {(suffix, captures)} if char in WORD_CHARS else set()
        if token == ".":
            return {(suffix, captures)}
        if token.startswith("[^") and len(token) > 3:
            return {(suffix, captures)} if char not in token[2:-1] else set()
        if token.startswith("[") and len(token) > 2:
            return {(suffix, captures)} if char in token[1:-1] else set()

        return {(suffix, captures)} if char == token else set()

    def match(self, line):
        """
        Checks if the configured pattern matches the given line of text.
        """
        initial_captures = (None,) * (self.num_groups + 1)

        if self.pattern.startswith('^'):
            results = self._match_recursive(
                self.pattern[1:], line, initial_captures, 1
            )
            return bool(results)

        # If not anchored, try to match at every position in the line
        for i in range(len(line) + 1):
            if self._match_recursive(self.pattern, line[i:], initial_captures):
                return True
        return False


def get_input_lines(args):
    """
    Yields lines of text from files, directories, or stdin.

    Each yielded item is a tuple: (source_name, line_content).
    'source_name' is the file path or "<stdin>".
    """
    if args.recursive:
        if not args.paths:
            print("Error: -r/--recursive requires a directory path.", file=sys.stderr)
            return
        directory = args.paths[0]
        for dirpath, _, filenames in os.walk(directory):
            for filename in sorted(filenames):
                filepath = os.path.join(dirpath, filename)
                try:
                    with open(filepath, 'r', errors='ignore') as f:
                        for line in f:
                            yield filepath, line.rstrip('\n')
                except OSError:
                    # Ignore files that can't be opened (e.g., permission errors)
                    pass
    elif args.paths:
        for path in args.paths:
            if not os.path.exists(path):
                print(f"grep: {path}: No such file or directory", file=sys.stderr)
                continue
            if os.path.isdir(path):
                print(f"grep: {path}: Is a directory", file=sys.stderr)
                continue
            try:
                with open(path, 'r', errors='ignore') as f:
                    for line in f:
                        yield path, line.rstrip('\n')
            except OSError as e:
                print(f"grep: {path}: {e.strerror}", file=sys.stderr)
    else:
        # Read from standard input
        for line in sys.stdin:
            yield "<stdin>", line.rstrip('\n')


def main():
    """Main function to parse arguments and run the grep tool."""
    parser = argparse.ArgumentParser(
        description="A grep-like tool with a custom regex engine."
    )
    parser.add_argument(
        "-E", dest="pattern", required=True, help="The pattern to search for."
    )
    parser.add_argument(
        "-r", "--recursive", action="store_true",
        help="Recursively search directories."
    )
    parser.add_argument(
        "paths", nargs='*',
        help="Paths to files or directories to search."
    )
    args = parser.parse_args()

    try:
        engine = RegexEngine(args.pattern)
    except Exception as e:
        print(f"Error parsing pattern: {e}", file=sys.stderr)
        exit(2)

    found_any_match = False
    print_prefix = len(args.paths) > 1 or args.recursive

    for source, line_content in get_input_lines(args):
        if engine.match(line_content):
            found_any_match = True
            if print_prefix and source != "<stdin>":
                print(f"{source}:{line_content}")
            else:
                print(line_content)

    if found_any_match:
        exit(0)
    else:
        exit(1)


if __name__ == "__main__":
    main()