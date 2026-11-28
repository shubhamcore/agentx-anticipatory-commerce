# AgentX V5 | Shopping requests that change mid-sentence

A shopping agent hearing “size seven, if you have it” must decide whether to show a product before the shopper finishes. The same words can precede a thank you, a size correction or an additional constraint. The Techfest evaluator rewards an early correct display and charges a larger penalty when that display becomes wrong.

AgentX V5 updates category, colour, brand, size and price filters after every incoming word. At completion it checks for ambiguity, looks up eligible products through the counted search interface, and ranks them using model names, supported colour readings and explicit price preferences. When a colour phrase has several plausible catalogue readings, a single search covers all readings before ranking.

We compared a closing-phrase rule, explicit confirmation, a statistical estimate of early-display value, and a hybrid policy with a risk bound. Synthetic requests used separate product families for fitting, selection and final evaluation. The closing rule made 144 wrong displays on 192 validation requests. Explicit confirmation made 72. Neither statistical policy found a profitable early release under that mix of endings. We selected completion with deferred search.

On all 300 official public development requests, V5 returned 300 correct final answers, made zero wrong commits, and used one counted search per request. The score rose from 39.9933 to 40.0000 by removing one wasted search. Both versions earned zero ordinary earliness. On 192 synthetic holdout requests, V5 returned all final answers or required abstentions correctly, with zero wrong displays.

The runtime uses Python's standard library and runs offline. Ordinary-request anticipation remains unresolved. The public set influenced earlier parser development, the synthetic holdout uses related templates, and human validation is pending.
