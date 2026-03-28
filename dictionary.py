"""
dictionary.py — Load English word list and build a Trie for fast prefix lookups.
Uses NLTK words corpus (included in Anaconda). Falls back to a small built-in list.
"""

END = "$"


class Trie:
    def __init__(self):
        self.root = {}

    def insert(self, word: str):
        node = self.root
        for ch in word:
            node = node.setdefault(ch, {})
        node[END] = True

    def has_prefix(self, prefix: str) -> bool:
        node = self.root
        for ch in prefix:
            if ch not in node:
                return False
            node = node[ch]
        return True

    def is_word(self, word: str) -> bool:
        node = self.root
        for ch in word:
            if ch not in node:
                return False
            node = node[ch]
        return END in node


def build_trie(min_len: int = 3) -> Trie:
    words = _load_words()
    trie = Trie()
    count = 0
    for w in words:
        w = w.lower().strip()
        if len(w) >= min_len and w.isalpha():
            trie.insert(w)
            count += 1
    print(f"[Dictionary] Loaded {count:,} words.")
    return trie


def _load_words():
    import os

    # Try a local words.txt first (drop any word list here)
    local_path = os.path.join(os.path.dirname(__file__), "words.txt")
    if os.path.exists(local_path):
        print(f"[Dictionary] Source: {local_path}")
        with open(local_path, encoding="utf-8", errors="ignore") as f:
            return f.readlines()

    # Try NLTK first (comes with Anaconda)
    try:
        import nltk
        try:
            from nltk.corpus import words as nltk_words
            w = nltk_words.words()
            print("[Dictionary] Source: NLTK corpus")
            return w
        except LookupError:
            nltk.download("words", quiet=True)
            from nltk.corpus import words as nltk_words
            w = nltk_words.words()
            print("[Dictionary] Source: NLTK corpus (just downloaded)")
            return w
    except Exception as e:
        print(f"[Dictionary] NLTK unavailable: {e}")

    # Try system word file (Linux/Mac)
    for path in ["/usr/share/dict/words", "/usr/dict/words"]:
        if os.path.exists(path):
            print(f"[Dictionary] Source: {path}")
            with open(path) as f:
                return f.readlines()

    # Last resort: minimal built-in list (only for testing)
    print("[Dictionary] WARNING: using tiny fallback word list — words WILL NOT be found!")
    print("[Dictionary] FIX: place a words.txt file next to main.py")
    return FALLBACK_WORDS


FALLBACK_WORDS = [
    "the","and","for","are","but","not","you","all","can","had",
    "her","was","one","our","out","day","get","has","him","his",
    "how","man","new","now","old","see","two","way","who","boy",
    "did","its","let","put","say","she","too","use","into","go",
    "big","no","on","at","in","it","is","be","as","at","so","we",
    "he","by","do","if","me","my","up","an","go","to","of","or",
    "on","at","in","it","is","no","us","an","ox","ant","ants",
    "note","tone","tonal","loan","into","lingo","gout","tout","oust",
    "toil","toils","nail","nails","tail","tails","lint","lints",
    "alto","alton","ton","tan","can","cat","bat","ball","tall",
    "toll","tool","cool","coal","goal","goat","boat","beat","bean",
    "lean","loan","moan","groan","train","trail","trail","nation",
    "lotion","notion","option","ination",
]
