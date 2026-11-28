"""Create the V7 submission PDF and trace replay assets."""
import sys

from v5_media import ROOT, Tools, encode, render_cards
from submission_v7 import Agent

FOLDER = ROOT / "submission/v7"
STAGING = ROOT / "tmp/v7_media"


def build():
    agent = Agent(Tools(), prepare_early=True)
    agent.start(None)
    trace = []
    for clause in ("Pacevo red running shoes size 8 budget 4000", "Wait, black",
                   "No, I decided on blue"):
        for word in clause.split():
            output = agent.observe(word)
        trace.append(f"{clause}  |  {output['filters'].get('colour', 'pending')}")
    answer = agent.finish()
    cards = [
        ("Product searches that survive revisions",
         ["Late sizes and price ranges", "Explicit revisions and model exclusions", "Counted retrieval"],
         "A shopper can change their mind just before finishing a sentence. AgentX reads the request one word at a time. Version seven improves the parser for explicit revisions, ranges and model names while testing where it might make sense to show a result earlier."),
        ("One request, three colour readings",
         trace + [f"Final answer {answer}  |  {agent.searches} counted search"],
         "Here is a recorded replay from the Python agent. In optional prefetch mode it loads the category once. The shopper changes from red to black and then chooses blue. The agent uses the final requirements to select from the counted search results."),
        ("A unique product can still change",
         ["Unique candidate plus two stable words", "Unique candidate plus four stable words", "Unique candidate plus a closing phrase"],
         "We tested three possible early release rules. Each used a unique match from a counted search. The strongest signal in a prefix still cannot distinguish two shoppers who use the same words up to that point and give different requirements afterward."),
        ("The public benchmark",
         ["300/300 correct final answers", "0 wrong commits  |  0 words early", "40.00 vs organizer baseline 20.00"],
         "The unchanged official evaluator scores version seven at forty on public development. It answers all three hundred requests correctly at one counted search each. The competition entry releases only at the completion event, so this result includes no earliness bonus."),
        ("Robustness and evidence",
         ["Repeated revisions and price ranges", "Short model names and category collisions", "Human-written validation pending"],
         "The earlier model authored tests helped us find gaps in request parsing. We repaired the language rules and kept the cases as regression evidence. The synthetic matched prefix tests show what can go wrong when a policy treats stability or a sign off as permission to release."),
        ("Reproduce V7",
         ["python run_all.py", "python scripts/benchmark_v7.py", "Official entry: submission_v7.py"],
         "The submission includes the source, benchmark reports, regression tests and exact public evaluator outputs. The runtime uses the standard library and the official counted search tool. The open problem is earning earlier display without sacrificing reliability on requests from unseen shoppers.")
    ]
    render_cards(cards, FOLDER, STAGING, "V7")


if __name__ == "__main__":
    if sys.argv[1] == "build":
        build()
    else:
        encode(FOLDER, STAGING)
