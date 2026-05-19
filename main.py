"""
Regex Engine - Custom regex parser and matcher built from scratch.
Supports basic regex operations without using the re module.
"""

import os
import sys
from datetime import datetime

from colorama import Fore, Style, init
init()

# ─────────────────────────────────────────────────────────────────────────────
#  HELPERS
# ─────────────────────────────────────────────────────────────────────────────
def get_timestamp() -> str:
    return datetime.now().strftime("%H:%M:%S")

def log(log_type: str, message: str):
    timestamp = get_timestamp()
    if log_type == "COP":
        tag = f"{Fore.GREEN}COP{Style.RESET_ALL}"
    elif log_type == "DBG":
        tag = f"{Fore.RED}DBG{Style.RESET_ALL}"
    elif log_type == "WAR":
        tag = f"{Fore.YELLOW}WAR{Style.RESET_ALL}"
    elif log_type == "INF":
        tag = f"{Fore.BLUE}INF{Style.RESET_ALL}"
    elif log_type == "SYS":
        tag = f"{Fore.MAGENTA}SYS{Style.RESET_ALL}"
    else:
        tag = f"{Fore.WHITE}{log_type}{Style.RESET_ALL}"
    print(f"{Fore.WHITE}{timestamp}{Style.RESET_ALL}  {tag}  {Fore.WHITE}{message}{Style.RESET_ALL}")

# ─────────────────────────────────────────────────────────────────────────────
#  AST NODES
# ─────────────────────────────────────────────────────────────────────────────
class Literal:
    def __init__(self, char):
        self.char = char
    def __repr__(self):
        return f"Lit({self.char})"

class Dot:
    def __repr__(self):
        return "Dot"

class CharClass:
    def __init__(self, chars, negated=False):
        self.chars = chars
        self.negated = negated
    def __repr__(self):
        return f"Class({'!' if self.negated else ''}{self.chars})"

class Anchor:
    def __init__(self, kind):
        self.kind = kind  # "start" or "end"
    def __repr__(self):
        return f"Anchor({self.kind})"

class Quantifier:
    def __init__(self, node, min_count, max_count, greedy=True):
        self.node = node
        self.min_count = min_count
        self.max_count = max_count
        self.greedy = greedy
    def __repr__(self):
        return f"Quant({self.node},{self.min_count},{self.max_count})"

class Concat:
    def __init__(self, nodes):
        self.nodes = nodes
    def __repr__(self):
        return f"Concat({self.nodes})"

class Alternation:
    def __init__(self, left, right):
        self.left = left
        self.right = right
    def __repr__(self):
        return f"Alt({self.left}|{self.right})"

class Group:
    def __init__(self, node, index):
        self.node = node
        self.index = index
    def __repr__(self):
        return f"Group({self.index},{self.node})"

# ─────────────────────────────────────────────────────────────────────────────
#  PARSER
# ─────────────────────────────────────────────────────────────────────────────
class Parser:
    def __init__(self, pattern):
        self.pattern = pattern
        self.pos = 0
        self.group_count = 0

    def peek(self):
        if self.pos < len(self.pattern):
            return self.pattern[self.pos]
        return None

    def advance(self):
        ch = self.pattern[self.pos]
        self.pos += 1
        return ch

    def parse(self):
        node = self.parse_alternation()
        return node

    def parse_alternation(self):
        left = self.parse_concat()
        while self.peek() == '|':
            self.advance()
            right = self.parse_concat()
            left = Alternation(left, right)
        return left

    def parse_concat(self):
        nodes = []
        while self.peek() is not None and self.peek() not in ('|', ')'):
            nodes.append(self.parse_quantifier())
        if len(nodes) == 1:
            return nodes[0]
        return Concat(nodes)

    def parse_quantifier(self):
        node = self.parse_atom()
        ch = self.peek()

        if ch == '*':
            self.advance()
            greedy = self.peek() != '?'
            if not greedy:
                self.advance()
            return Quantifier(node, 0, float('inf'), greedy)
        elif ch == '+':
            self.advance()
            greedy = self.peek() != '?'
            if not greedy:
                self.advance()
            return Quantifier(node, 1, float('inf'), greedy)
        elif ch == '?':
            self.advance()
            greedy = self.peek() != '?'
            if not greedy:
                self.advance()
            return Quantifier(node, 0, 1, greedy)
        elif ch == '{':
            self.advance()
            min_c, max_c = self.parse_range()
            greedy = self.peek() != '?'
            if not greedy:
                self.advance()
            return Quantifier(node, min_c, max_c, greedy)

        return node

    def parse_range(self):
        num = ""
        while self.peek() and self.peek().isdigit():
            num += self.advance()
        min_c = int(num) if num else 0

        if self.peek() == ',':
            self.advance()
            num2 = ""
            while self.peek() and self.peek().isdigit():
                num2 += self.advance()
            max_c = int(num2) if num2 else float('inf')
        else:
            max_c = min_c

        if self.peek() == '}':
            self.advance()
        return min_c, max_c

    def parse_atom(self):
        ch = self.peek()

        if ch == '(':
            self.advance()
            self.group_count += 1
            idx = self.group_count
            node = self.parse_alternation()
            if self.peek() == ')':
                self.advance()
            return Group(node, idx)
        elif ch == '[':
            return self.parse_char_class()
        elif ch == '.':
            self.advance()
            return Dot()
        elif ch == '^':
            self.advance()
            return Anchor("start")
        elif ch == '$':
            self.advance()
            return Anchor("end")
        elif ch == '\\':
            self.advance()
            escaped = self.advance()
            if escaped == 'd':
                return CharClass("0123456789")
            elif escaped == 'w':
                return CharClass("abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789_")
            elif escaped == 's':
                return CharClass(" \t\n\r\f\v")
            elif escaped == 'D':
                return CharClass("0123456789", negated=True)
            elif escaped == 'W':
                return CharClass("abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789_", negated=True)
            elif escaped == 'S':
                return CharClass(" \t\n\r\f\v", negated=True)
            else:
                return Literal(escaped)
        else:
            self.advance()
            return Literal(ch)

    def parse_char_class(self):
        self.advance()  # skip [
        negated = False
        if self.peek() == '^':
            negated = True
            self.advance()

        chars = ""
        while self.peek() and self.peek() != ']':
            ch = self.advance()
            if self.peek() == '-' and self.pos + 1 < len(self.pattern) and self.pattern[self.pos + 1] != ']':
                self.advance()  # skip -
                end_ch = self.advance()
                for c in range(ord(ch), ord(end_ch) + 1):
                    chars += chr(c)
            elif ch == '\\':
                escaped = self.advance()
                chars += escaped
            else:
                chars += ch

        if self.peek() == ']':
            self.advance()
        return CharClass(chars, negated)

# ─────────────────────────────────────────────────────────────────────────────
#  MATCHER
# ─────────────────────────────────────────────────────────────────────────────
class Matcher:
    def __init__(self, ast):
        self.ast = ast
        self.groups = {}

    def match_node(self, node, text, pos) -> list:
        """Returns list of possible positions after matching."""
        if isinstance(node, Literal):
            if pos < len(text) and text[pos] == node.char:
                return [pos + 1]
            return []

        elif isinstance(node, Dot):
            if pos < len(text) and text[pos] != '\n':
                return [pos + 1]
            return []

        elif isinstance(node, CharClass):
            if pos < len(text):
                in_class = text[pos] in node.chars
                if node.negated:
                    in_class = not in_class
                if in_class:
                    return [pos + 1]
            return []

        elif isinstance(node, Anchor):
            if node.kind == "start" and pos == 0:
                return [pos]
            elif node.kind == "end" and pos == len(text):
                return [pos]
            return []

        elif isinstance(node, Concat):
            positions = [pos]
            for child in node.nodes:
                next_positions = []
                for p in positions:
                    next_positions.extend(self.match_node(child, text, p))
                positions = list(set(next_positions))
                if not positions:
                    return []
            return positions

        elif isinstance(node, Alternation):
            results = self.match_node(node.left, text, pos)
            results.extend(self.match_node(node.right, text, pos))
            return list(set(results))

        elif isinstance(node, Group):
            results = self.match_node(node.node, text, pos)
            for r in results:
                self.groups[node.index] = text[pos:r]
            return results

        elif isinstance(node, Quantifier):
            return self.match_quantifier(node, text, pos)

        return []

    def match_quantifier(self, node, text, pos) -> list:
        results = []
        self._quant_recurse(node.node, text, pos, 0, node.min_count, node.max_count, node.greedy, results)
        return results

    def _quant_recurse(self, node, text, pos, count, min_c, max_c, greedy, results):
        if count >= min_c:
            results.append(pos)

        if count >= max_c:
            return

        next_positions = self.match_node(node, text, pos)
        for np in next_positions:
            if np > pos:  # must make progress
                self._quant_recurse(node, text, np, count + 1, min_c, max_c, greedy, results)

    def full_match(self, text) -> bool:
        positions = self.match_node(self.ast, text, 0)
        return len(text) in positions

    def search(self, text) -> tuple:
        for start in range(len(text)):
            self.groups = {}
            positions = self.match_node(self.ast, text, start)
            if positions:
                end = max(positions)
                if end > start:
                    return (start, end, text[start:end])
        return None

    def find_all(self, text) -> list:
        matches = []
        pos = 0
        while pos < len(text):
            self.groups = {}
            positions = self.match_node(self.ast, text, pos)
            if positions:
                end = max(positions)
                if end > pos:
                    matches.append((pos, end, text[pos:end]))
                    pos = end
                    continue
            pos += 1
        return matches

# ─────────────────────────────────────────────────────────────────────────────
#  ENGINE
# ─────────────────────────────────────────────────────────────────────────────
def compile_pattern(pattern: str) -> Matcher:
    parser = Parser(pattern)
    ast = parser.parse()
    return Matcher(ast)

# ─────────────────────────────────────────────────────────────────────────────
#  MAIN
# ─────────────────────────────────────────────────────────────────────────────
def main():
    if os.name == "nt":
        os.system("")
    os.system('cls' if os.name == 'nt' else 'clear')
    print("")
    log("SYS", "Regex Engine")
    log("INF", "Custom regex implementation (no re module)")
    log("INF", "Supports: . * + ? | [] [^] () {} \\d \\w \\s ^ $")
    print("")

    print(f"{Fore.LIGHTBLACK_EX}  Modes:{Style.RESET_ALL}")
    print(f"{Fore.WHITE}  1 - Interactive (REPL){Style.RESET_ALL}")
    print(f"{Fore.WHITE}  2 - Test suite{Style.RESET_ALL}")
    print("")

    mode = input(f"{Fore.LIGHTBLACK_EX}[{Fore.WHITE}?{Fore.LIGHTBLACK_EX}]{Style.RESET_ALL} Select mode: ").strip()

    if mode == "2":
        run_tests()
        return

    print("")
    log("INF", "Enter pattern and text. Type 'exit' to quit.")
    print("")

    while True:
        pattern = input(f"  {Fore.CYAN}pattern>{Style.RESET_ALL} ").strip()
        if pattern.lower() == "exit":
            break
        if not pattern:
            continue

        text = input(f"  {Fore.CYAN}text>{Style.RESET_ALL}    ").strip()

        try:
            matcher = compile_pattern(pattern)

            # Full match
            is_match = matcher.full_match(text)

            # Search
            search_result = matcher.search(text)

            # Find all
            all_matches = matcher.find_all(text)

            print("")
            log("COP" if is_match else "DBG", f"Full match | {'yes' if is_match else 'no'}")

            if search_result:
                start, end, matched = search_result
                log("COP", f"First match | '{matched}' at [{start}:{end}]")
            else:
                log("INF", "First match | none")

            if all_matches:
                matches_str = ", ".join(f"'{m[2]}'" for m in all_matches[:10])
                log("COP", f"All matches | {matches_str}")
            else:
                log("INF", "All matches | none")

            if matcher.groups:
                for idx, val in sorted(matcher.groups.items()):
                    log("INF", f"Group {idx} | '{val}'")

        except Exception as e:
            log("DBG", f"Error | {str(e)[:50]}")

        print("")

def run_tests():
    print("")
    log("SYS", "Running test suite")
    print("")

    tests = [
        ("abc", "abc", True),
        ("a.c", "abc", True),
        ("a.c", "aXc", True),
        ("a*", "", True),
        ("a*", "aaa", True),
        ("a+", "", False),
        ("a+", "aaa", True),
        ("a?b", "b", True),
        ("a?b", "ab", True),
        ("a|b", "a", True),
        ("a|b", "b", True),
        ("a|b", "c", False),
        ("[abc]", "b", True),
        ("[a-z]", "m", True),
        ("[^0-9]", "a", True),
        ("[^0-9]", "5", False),
        ("\\d+", "123", True),
        ("\\w+", "hello", True),
        ("(ab)+", "ababab", True),
        ("a{3}", "aaa", True),
        ("a{2,4}", "aaa", True),
    ]

    passed = 0
    failed = 0

    for pattern, text, expected in tests:
        try:
            matcher = compile_pattern(pattern)
            result = matcher.full_match(text)
            if result == expected:
                passed += 1
                log("COP", f"PASS | /{pattern}/ vs '{text}' = {result}")
            else:
                failed += 1
                log("DBG", f"FAIL | /{pattern}/ vs '{text}' expected {expected} got {result}")
        except Exception as e:
            failed += 1
            log("DBG", f"ERROR | /{pattern}/ | {str(e)[:30]}")

    print("")
    log("INF", f"Results | {passed} passed, {failed} failed")

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print(""); log("WAR", "Exit")
