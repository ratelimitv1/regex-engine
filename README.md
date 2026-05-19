# Regex Engine

Custom regex parser and matcher built from scratch. No re module used. Implements parsing, AST construction, and backtracking matcher.

---

## Features

- Literals, dot, character classes, negated classes
- Quantifiers: * + ? {n} {n,m}
- Alternation (|) and grouping ()
- Anchors: ^ $
- Shorthand: \d \w \s \D \W \S
- Full match, search, find all
- Built-in test suite
- Interactive REPL mode

---

## Requirements

- Python 3.8+
- colorama

---

## Installation

```bash
git clone https://github.com/ratelimitv1/regex-engine.git
cd regex-engine
pip install -r requirements.txt
```

---

## Usage

```bash
python main.py
```

---

## License

MIT
