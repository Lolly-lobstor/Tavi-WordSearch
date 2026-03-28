"""
word_solver.py — Boggle-style word finder.

Finds all valid words in a grid where you can move to any of the 8
adjacent cells (horizontal, vertical, diagonal), using each cell at most once.
"""

from dictionary import Trie


def solve(grid: list[list[str]], trie: Trie, min_len: int = 3) -> list[tuple]:
    """
    Find all valid words in the grid.
    Returns list of (word, path) sorted by word length descending (longest first).
    path = list of (row, col) tuples.
    """
    rows = len(grid)
    cols = len(grid[0]) if rows else 0
    results = {}  # word -> path (keep one path per word)

    def dfs(r, c, word, path, visited):
        if len(word) >= min_len and trie.is_word(word):
            if word not in results:
                results[word] = list(path)

        for dr in (-1, 0, 1):
            for dc in (-1, 0, 1):
                if dr == 0 and dc == 0:
                    continue
                nr, nc = r + dr, c + dc
                if 0 <= nr < rows and 0 <= nc < cols and (nr, nc) not in visited:
                    ch = grid[nr][nc].lower()
                    new_word = word + ch
                    if trie.has_prefix(new_word):
                        visited.add((nr, nc))
                        path.append((nr, nc))
                        dfs(nr, nc, new_word, path, visited)
                        path.pop()
                        visited.remove((nr, nc))

    for r in range(rows):
        for c in range(cols):
            ch = grid[r][c].lower()
            if trie.has_prefix(ch):
                dfs(r, c, ch, [(r, c)], {(r, c)})

    # Sort: longest first, then alphabetical
    sorted_words = sorted(results.items(), key=lambda x: (-len(x[0]), x[0]))
    return [(word, path) for word, path in sorted_words]


def print_solution(words: list[tuple], grid: list[list[str]]):
    print(f"\nFound {len(words)} words:")
    for i, (word, path) in enumerate(words):
        coords = " -> ".join(f"({r},{c})={grid[r][c]}" for r, c in path)
        print(f"  {i+1:3}. {word:<15} {coords}")
