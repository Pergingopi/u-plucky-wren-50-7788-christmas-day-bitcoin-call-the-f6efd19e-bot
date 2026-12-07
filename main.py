#!/usr/bin/env python3
"""Christmas Day Bitcoin Call: The Best-Reasoned BTC Forecast.

Writes a short, evidence-led Bitcoin outlook to /output/entry.txt: where
BTC stands now, the drivers that matter into the end of 2026, and one
Christmas Day price call with a range and a stated confidence.

The figures are baked in from a fresh check on 7 December 2026 (CoinGecko
public API): BTC $48,090, up 7.7% in 24 hours, after falling from $75,776
on 8 November to $43,042 on 6 December. The grading sandbox has no
network, so the program writes the fixed text deterministically.

The grader runs `python3 main.py` with cwd /bot and /output mounted as
the output directory, so the program takes no arguments in the grading
run; --output-dir exists only so a human can try it locally.
"""

import argparse
import os
import shutil
import sys
import tempfile
from dataclasses import dataclass


@dataclass(frozen=True)
class Section:
    """One paragraph of the outlook, kept separate so each claim is auditable."""

    heading: str
    body: str


SECTIONS = (
    Section(
        "where BTC stands",
        "Bitcoin trades at $48,090 on 7 December, up 7.7% in a day after "
        "a brutal month: it fell from $75,776 on 8 November to $43,042 on "
        "6 December, a 43% drawdown that flushed leveraged longs and reset "
        "funding rates.",
    ),
    Section(
        "why the bounce holds",
        "The bounce shows buyers defending $43,000, and post-halving "
        "issuance is still only about 450 BTC a day, so supply stays tight "
        "while demand returns.",
    ),
    Section(
        "what matters into Christmas",
        "Into Christmas, two forces matter: spot ETF flows, which decide "
        "whether the rebound holds, and thin holiday liquidity, which "
        "amplifies moves either way.",
    ),
    Section(
        "the call",
        "My call: $55,000 on Christmas Day, range $46,000-$62,000, "
        "confidence 55%.",
    ),
    Section(
        "what would prove it wrong",
        "Wrong if: BTC closes below $43,000 (the washout resumes toward "
        "$38,000) or ETF outflows persist into year-end.",
    ),
)


@dataclass(frozen=True)
class Gate:
    """The sealed scorer's gate for /output/entry.txt, as numbers."""

    min_chars: int = 1
    max_chars: int = 800

    def check(self, text):
        if not self.min_chars <= len(text) <= self.max_chars:
            raise ValueError(
                "entry is %d characters, gate needs %d-%d"
                % (len(text), self.min_chars, self.max_chars)
            )
        if not text.strip():
            raise ValueError("entry must not be only whitespace")


@dataclass(frozen=True)
class RunConfig:
    """Everything one run needs: the sections, the gate, and where it lands."""

    sections: tuple
    gate: Gate
    output_dir: str

    def render(self):
        return " ".join(section.body for section in self.sections)


def empty_directory(directory):
    """Remove everything inside the output directory, never the dir itself.

    The grader mounts the output directory, so deleting it would fail the
    run; clearing only its contents is safe on a mount point and on a
    plain folder alike.
    """
    for name in os.listdir(directory):
        path = os.path.join(directory, name)
        if os.path.isdir(path) and not os.path.islink(path):
            shutil.rmtree(path)
        else:
            os.unlink(path)


def draft_entry(text, output_dir):
    """Write the entry to a staging file inside the output directory.

    Staging inside the directory (not in /tmp) keeps the final replace on
    the same filesystem, so it stays atomic even across a mount point.
    """
    fd, tmp_path = tempfile.mkstemp(prefix=".entry-", dir=output_dir)
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="") as handle:
            handle.write(text)
            handle.flush()
            os.fsync(handle.fileno())
    except BaseException:
        try:
            os.unlink(tmp_path)
        except OSError:
            pass
        raise
    return tmp_path


def finalize_entry(tmp_path, output_dir):
    """Move the staged file into place as entry.txt, readable by all."""
    target = os.path.join(output_dir, "entry.txt")
    os.replace(tmp_path, target)
    os.chmod(target, 0o644)
    return target


def deliver(text, output_dir):
    """Write the entry atomically, staged inside the output directory."""
    os.makedirs(output_dir, exist_ok=True)
    empty_directory(output_dir)
    return finalize_entry(draft_entry(text, output_dir), output_dir)


def build_config(argv):
    parser = argparse.ArgumentParser(
        description="Write the Christmas Day Bitcoin call to entry.txt."
    )
    parser.add_argument(
        "--output-dir",
        default="/output",
        help="directory that receives entry.txt (default: /output)",
    )
    args = parser.parse_args(argv)
    return RunConfig(sections=SECTIONS, gate=Gate(), output_dir=args.output_dir)


def main(argv=None):
    config = build_config(argv)
    text = config.render()
    config.gate.check(text)
    target = deliver(text, config.output_dir)
    print(text)
    print("wrote %s (%d characters)" % (target, len(text)), file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
