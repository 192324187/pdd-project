# Quick comparison

Use trusted, tightly cropped, transparent dark SVG marks on equal optical bounds, with no external assets. For custom lettering, packaging or a different placement, design a tailored board. The tool creates a preview only. Inspect at full size and 24 px, correct visual weight, and share a rendered still with the editable concepts when feasible.

    python scripts/compare.py "Brand" "a.svg|Fold|A folded corner suggests a saved page." "b.svg|Index|A chunky tab stays clear at small sizes." -o directions.html

## Integrated selection

Use the chat interface for decisions. The HTML board is a visual reference. An offline page cannot submit a response to the conversation by itself.

1. Show the actual rendered board in the active conversation, or a working link to it if inline visuals are unavailable. Label each design with a stable letter and short title. Tell the user what submitting a choice will do within their requested scope.
2. Invoke the host’s native interactive question tool (for example, request_user_input_async when available). Send one compact group. Use a single-choice question for the logo, with options drawn from the displayed artwork. Keep board order and labels identical. Mark the recommendation in text. Include a way to request new directions. Accept free text for combinations or refinements.
3. One question usually suffices. Add a second single-choice question in the same submission only if a real, unresolved design choice would materially change the result. For example, show two relevant palette treatments alongside the marks and offer those plus “Designer’s choice”. Skip any known preference. For independent brands, use one clearly named question per pending selection in small groups. Never ask whether to proceed.
4. Stay in the active task while the host supports waiting. An asynchronous tool returning immediately only means the prompt was sent. Use the host’s supported waiting mechanism and process incoming user messages. Do only neutral preparation while waiting. Do not build unselected directions, poll repeatedly, or treat a default as consent. If the host must yield, leave the question pending and resume on the first reply. If interactive choices are unavailable, show the board with a single short letter-based prompt. No extra confirmation in either path.
5. Map the submitted letter and title to the actual approved SVG. Apply optional refinements, then immediately complete the requested deliverables. Respect “concepts only”, previously approved artwork, explicit delegation and requests to pause. On a request for new options, revise the board, keep useful feedback and present the choice again. If the reply conflicts with the board, clarify just that conflict.

### Example native prompt

After showing the comparison, explain that selecting a direction starts the full studio. Replace every example label with the current board’s actual titles.

- Which logo should lead the identity? Options A · Fold (recommended), B · Index, C · Orbit, Explore new directions.
- Optional when two color studies are shown and undecided — Which palette should I use? Options Designer’s choice, Ink and cobalt, Pine and ivory.

A single submission of B and Pine and ivory starts the build with B’s original geometry and the selected colors. An unanswered prompt leaves the build pending. A request to see B larger calls for a preview only.

## Behavior checks

- “Logo for Kite, a kids’ library.” Draw options immediately. Wait at the comparison. “First one” then triggers the complete studio.
- “I need branding.” Ask for name and purpose together. Style is optional.
- “B, rounder.” Refine B. Continue to the full studio unless the user explicitly limited the scope.
- “I love A’s spacing but none of the symbols.” Carry spacing into two fresh silhouettes.
- “Use this approved logo for a reel.” Preserve it and make the reel.
- “Pick for me and build everything.” Use judgment, explain the choice briefly and complete the studio.
