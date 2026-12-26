"""Validate the project-authored phrase tables; --check is offline and never writes.

Both tables are maintained by hand (see their respective Markdown files). This
script only verifies that every committed row is well formed, uses readings the
shipped character lexicon actually has, and still raises the weight of its
pinyin/text pair compared with the other default tables. Rows that no longer
change anything must be removed instead of silently kept.
"""
from __future__ import annotations

import argparse
import collections
import hashlib
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TABLE = Path("data/pinyin/recent_phrases.tsv")
PRACTICAL = Path("data/pinyin/practical_phrases.tsv")
CHARACTERS = Path("data/pinyin/base_lexicon.tsv")
READING = re.compile(r"[a-z]+(?:'[a-z]+)*\Z")
TIER_WEIGHTS = (4096, 2048, 1024, 512, 256, 128, 64, 32, 16, 8)
OTHER_DEFAULT = [
    Path("data/pinyin/base_lexicon.tsv"),
    Path("data/pinyin/phrases/phrase_lexicon.tsv"),
    Path("data/pinyin/everyday_phrases.tsv"),
    Path("data/pinyin/vocabulary/expanded.tsv"),
    Path("data/pinyin/rime_ice/lexicon.tsv"),
]
OTHER_DEFAULT += [
    p.relative_to(ROOT)
    for p in sorted((ROOT / "data/pinyin/categories").glob("*.tsv"))
    if p.name not in {"provenance.tsv", "rejected.tsv"}
]


def han_word(word: str) -> bool:
    return bool(word) and all(
        c == "〇" or any(a <= ord(c) <= b for a, b in (
            (0x3400, 0x4DBF), (0x4E00, 0x9FFF), (0xF900, 0xFAFF),
            (0x20000, 0x323AF),
        )) for c in word)


def character_readings(root: Path) -> dict[str, dict[str, int]]:
    readings: dict[str, dict[str, int]] = collections.defaultdict(dict)
    for line in (root / CHARACTERS).read_text(encoding="utf-8").splitlines():
        if not line.strip() or line.startswith("#"):
            continue
        key, text, raw_weight = line.split("\t")
        if len(text) == 1:
            weight = int(raw_weight)
            readings[text][key] = max(readings[text].get(key, 0), weight)
    return readings


def other_default_pairs(root: Path, table: Path = TABLE,
                        words: set[str] | None = None) -> dict[tuple[str, str], int]:
    # Both manual tables are small. Only keep potentially overlapping records
    # from the millions of rows in the default sources.
    pairs: dict[tuple[str, str], int] = {}
    for path in OTHER_DEFAULT + [PRACTICAL if table == TABLE else TABLE]:
        with (root / path).open(encoding="utf-8") as lines:
            for line in lines:
                if not line.strip() or line.startswith("#"):
                    continue
                key, text, raw_weight = line.split("\t")
                if words is None or text in words:
                    pair = (key, text)
                    pairs[pair] = max(int(raw_weight), pairs.get(pair, 0))
    return pairs


def check(root: Path, table: Path = TABLE) -> dict:
    characters = character_readings(root)
    syllables = {s for readings in characters.values() for key in readings for s in key.split("'")}
    raw = (root / table).read_bytes()
    lines = raw.decode("utf-8").splitlines()
    words = {line.split("\t")[1] for line in lines if "\t" in line and not line.startswith("#")}
    others = other_default_pairs(root, table, words)
    existing_words = {text for _, text in others}
    seen: set[tuple[str, str]] = set()
    tiers: collections.Counter[int] = collections.Counter()
    added = raised = 0
    from_automatic = 0
    for number, line in enumerate(lines, start=1):
        if not line.strip() or line.startswith("#"):
            continue
        fields = line.split("\t")
        if len(fields) != 3:
            raise ValueError(f"{table}:{number}: expected pinyin, text and weight")
        key, text, raw_weight = fields
        weight = int(raw_weight)
        if not READING.fullmatch(key):
            raise ValueError(f"{table}:{number}: invalid pinyin {key!r}")
        if not han_word(text) or len(text) < 2:
            raise ValueError(f"{table}:{number}: text must be a Chinese word of two or more characters")
        if weight not in (TIER_WEIGHTS if table == TABLE else (1, 8, 128)):
            raise ValueError(f"{table}:{number}: weight {weight} is not a documented tier")
        if len(key.split("'")) != len(text):
            raise ValueError(f"{table}:{number}: syllable count does not match {text!r}")
        for character, syllable in zip(text, key.split("'")):
            if syllable not in syllables:
                raise ValueError(f"{table}:{number}: unknown syllable {syllable!r}")
            if ((table == PRACTICAL or character in characters)
                    and syllable not in characters.get(character, {})):
                raise ValueError(f"{table}:{number}: {character!r} has no reading {syllable!r}")
        pair = (key, text)
        if pair in seen:
            raise ValueError(f"{table}:{number}: duplicate pair {key} {text}")
        seen.add(pair)
        existing = others.get(pair, 0)
        if table == PRACTICAL and text in existing_words:
            raise ValueError(f"{table}:{number}: expected a new word, got {text!r}")
        if existing >= weight:
            raise ValueError(
                f"{table}:{number}: {key} {text} already has weight {existing}; remove the row"
            )
        if existing == 0:
            added += 1
        else:
            raised += 1
            if existing <= 1:
                from_automatic += 1
        tiers[weight] += 1
    return {
        "rows": len(seen),
        "new_pairs": added,
        "raised_pairs": raised,
        "raised_from_automatic_readings": from_automatic,
        "by_weight": dict(sorted(tiers.items(), reverse=True)),
        "bytes": len(raw),
        "sha256": hashlib.sha256(raw).hexdigest(),
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", required=True)
    parser.add_argument("--table", choices=("recent", "practical"), default="recent")
    args = parser.parse_args()
    report = check(ROOT, PRACTICAL if args.table == "practical" else TABLE)
    print(json.dumps(report, ensure_ascii=True, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
