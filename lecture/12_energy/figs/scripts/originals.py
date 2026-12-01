"""The command line both of this deck's extract_*.py scripts share: one or
more original .pptx files, each recognised by its file name (12_energy.pptx,
sustainability.pptx) and handed to the matching function of the script.
Not a generator -- build_figs.py only runs make_*.py."""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.normpath(os.path.join(HERE, "..", "..", "..", "..", "tools")))

from pptx_extract import Deck, open_deck  # noqa: E402


def run(doc, handlers):
    """Open every .pptx named on the command line and call handlers[<file
    stem>](deck) for it; without arguments, exit with the usage line of
    `doc` (the calling script's docstring)."""
    open_deck(doc).zip.close()
    for path in sys.argv[1:]:
        stem = os.path.splitext(os.path.basename(path))[0]
        if stem not in handlers:
            raise SystemExit("%s: expected one of %s" % (
                path, ", ".join(n + ".pptx" for n in handlers)))
        with Deck(path) as deck:
            handlers[stem](deck)
