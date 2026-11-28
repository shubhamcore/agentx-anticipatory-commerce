"""Build V6 submission PDFs and the recorded agent trace."""
import sys

from v5_media import ROOT, Tools, encode, render_cards
from submission_v6 import Agent

FOLDER = ROOT / "submission/v6"
STAGING = ROOT / "tmp/v6_media"

def build():
    agent = Agent(Tools(), prepare_early=True)
    agent.start(None)
    trace = []
    for clause in ("Strydo navy sandals under 1400", "Cushion model", "I have checked the size now: 11"):
        for word in clause.split():
            output = agent.observe(word)
        trace.append(f"{clause}  |  Size {output['filters'].get('size', 'pending')}")
    answer = agent.finish()
    cards = [
        ("Requirements can arrive late",
         ["Size can arrive after a price or model.", "A shopper may rule out a model at the end."],
         "A shopper has already described the sandals they want, but they check the size only after mentioning colour, brand and budget. Version six handles the measured size when it arrives. It also supports excluding a model without losing the positive model preference."),
        ("One counted search, then recheck",
         trace + [f"Final answer {answer}  |  {agent.searches} counted search"],
         "Here is a live trace recorded from the Python agent with reversible preparation enabled. A category search runs before the size is known. The full request adds size eleven, and the agent filters the cached rows at completion. It displays only the product that matches the completed constraints."),
        ("When a sign-off is followed by a change",
         ["192 synthetic matched-prefix requests", "Experimental sign-off rule made 144 wrong displays.", "V6 had 0 wrong displays."],
         "The words that is all can be followed by a thank you, a size correction or a new constraint. We tested an experimental policy that commits on those words. It made a hundred and forty four wrong displays. The official interface supplies a reliable completion event when it calls finish."),
        ("All 300 public requests",
         ["300 out of 300 correct  |  0 wrong commits", "40.00 official score  |  V5 also scored 40.00", "1 search per request  |  0 words early"],
         "Version six preserved all three hundred correct answers on official public development data. It scores forty with one counted search per request. Prefetch used one extra search across the full set, so the default competition mode waits until completion to search and display."),
        ("Late constraints and regression results",
         ["Late-constraint subset: 3/6 to 6/6", "160 model-authored cases: 147 to 151 correct", "1,040 historical stress cases: zero wrong commits"],
         "The late constraint repairs fixed all three known misses in the earlier model authored suite. These cases were inspected to diagnose the parser. They are now regression tests. Further testing with requests written by real shoppers is still needed."),
        ("Reproduce the evaluation",
         ["python run_all.py", "python scripts/benchmark_v6.py", "Entry point: submission_v6.py"],
         "The submission includes the full source, the unchanged evaluator, recorded results and test commands. Ordinary requests still earn zero earliness. The runtime can prepare earlier while keeping display tied to completion. Separate tests report what happens when that protection is removed.")
    ]
    render_cards(cards, FOLDER, STAGING, "V6")

if __name__ == "__main__":
    if sys.argv[1] == "build":
        build()
    else:
        encode(FOLDER, STAGING)
