## 0s  Product searches that survive revisions

A shopper can change their mind just before finishing a sentence. AgentX reads the request one word at a time. Version seven improves the parser for explicit revisions, ranges and model names while testing where it might make sense to show a result earlier.

## 30s  One request, three colour readings

Here is a recorded replay from the Python agent. In optional prefetch mode it loads the category once. The shopper changes from red to black and then chooses blue. The agent uses the final requirements to select from the counted search results.

## 60s  A unique product can still change

We tested three possible early release rules. Each used a unique match from a counted search. The strongest signal in a prefix still cannot distinguish two shoppers who use the same words up to that point and give different requirements afterward.

## 90s  The public benchmark

The unchanged official evaluator scores version seven at forty on public development. It answers all three hundred requests correctly at one counted search each. The competition entry releases only at the completion event, so this result includes no earliness bonus.

## 120s  Robustness and evidence

The earlier model authored tests helped us find gaps in request parsing. We repaired the language rules and kept the cases as regression evidence. The synthetic matched prefix tests show what can go wrong when a policy treats stability or a sign off as permission to release.

## 150s  Reproduce V7

The submission includes the source, benchmark reports, regression tests and exact public evaluator outputs. The runtime uses the standard library and the official counted search tool. The open problem is earning earlier display without sacrificing reliability on requests from unseen shoppers.