# Writing a visual investigation

Use this with [Research Notes](../SKILL.md) and [technical diagrams](../../technical-diagrams/SKILL.md). This is a way of reasoning through a note. Keep the parts the reader needs. Change the headings and layout with the question.

## Start where the evidence gets interesting

Read the tested source, trace and counterexample before drafting. In scratch space, pair each claim with the object, owner, observation, revision and limit that support it. Choose one object the reader can follow. A method name is useful when the reader can see what goes into it and what comes back changed.

- Begin at the moment two observations seem incompatible. Use the author's actual voice and the smallest concrete detail that makes the problem visible. If there was no incident, explain the mechanism directly.
- Let the reader form a prediction. Show the observation that would distinguish two explanations. Put the surprising line, state or measurement next to the question it answers. Introduce a term when the reader first needs it.
- Start a new section when the question changes. If adjacent paragraphs could trade places, check which one sets up the next test. Cut repeated conclusions, stock transitions and generic recommendations.
- Follow the branch that changed the diagnosis. Keep a failed approach when it rules something out. Preserve the distinction between the sequence in a controlled replay and the author's discovery process.
- End with a usable test or a boundary. Name the condition under which the conclusion would stop holding.

In [AgentTeams #1955](../examples/agentteams-retry.html), “improve cancellation handling” hides the problem. The actual starting point is a successful cancellation followed by a successful acceptance of the same result. The first project PUT gets 409 on **both** revisions. Stop the diagram there and ask what the retry is entitled to reuse. A later 409 on a different request needs a separate explanation. Show the no-cancellation control to rule out a patch that rejects all work. This is a focused excerpt from the [existing investigation](../../../../docs/agentteams-task-reliability.md).

## Match the view to the hard part

| Reader question | Useful first view | What to put next to it |
| --- | --- | --- |
| Where does a request cross an ownership boundary? | Layered dependency map with one route in heavier strokes | Numbered call trace with revision-pinned source links and observable input/output |
| How can two operations both succeed? | Sequence with one lane per owner and a marked interleaving | Branches starting at the same event, then a read-back of the same fields |
| Why did the cost change? | Aligned query plans or a common-scale comparison of work done | Same input, result equality, statistic, unit, population and a counterexample |
| Which state survives a restart? | Lifecycle tracing one identifier across the persistence boundary | Last durable write, first read after restart, retry policy and termination |
| How do several patches relate? | One shared state or failure path with independently verified changes attached | Links to the relevant PRs at the point of change, then remaining limits |

For a large implementation map, first locate the boundary and verbs. Draw the static structure with enough context to orient the reader. Trace a particular request separately. Match numbered stops across diagram and prose. Use a small source index only when readers will look up files again. Keep validation, fallback and failure paths visible where the normal route changes. A dependency arrow can point in the opposite direction to a call. Label both explicitly. Never infer a runtime sequence from imports alone.

## Use HTML to express the relationship

Start from the [worked example](../examples/agentteams-retry.html) as a local copy outside the published tree. Keep its document shell, responsive typography and print rules if useful. Replace the case, sources, diagram, navigation, captions and headings. Check for leftover identifiers. Build a single offline HTML file from reviewed material. Write the main narrative in the requested language, defaulting to Simplified Chinese. Prepare the normal bilingual article in the same writing workflow.

1. Put the question and observation in the first viewport. Use anchor links to answerable questions for longer documents. Keep a logical reading order with CSS disabled.
2. Use native SVG for geometry and HTML for prose, source links and tables. Use a single coordinate system per view. Place an explanatory caption and a direct source near each figure. Scope IDs to avoid collisions. Keep diagram text selectable and provide a title, description and prose equivalent. In a standalone exported SVG include its own styles and namespace.
3. Use CSS grid for matched alternatives, with the same labels in the same order. Stack them in document order on narrow screens. Recompose a wide diagram into a compact trace when shrinking it would hide the critical event. Retain the same event numbers, labels, evidence and ordering. Do not require panning to discover the cause.
4. Use native disclosure for a long trace or replication details. Keep the decision, main evidence and critical limitations visible. A table needs a caption and scoped headers. Explain why the denominator matters. Link revision IDs to the actual code and observations to the underlying record.
5. Retain the repository's black, white and neutral grays. Use emphasis, line styles, placement and labels. Provide visible focus, dark and light schemes, and a legible print layout. Use system fonts. Avoid remote dependencies, trackers, inline handlers, scripts and embedded site navigation. Escape source excerpts as text. Ordinary outbound source links are useful.

## Validate and read it back

Use the upstream [htmlify implementation map](https://zakelfassi.github.io/htmlify/examples/htmlify/implementation-map.html) as the reference for connecting structure, critical path, checks and source locations. The [htmlify skill](https://github.com/zakelfassi/htmlify/blob/3a8543b3ed651e583f052e96e81e017d7ad9c883/skills/htmlify/SKILL.md) provides artifact selection and standalone HTML conventions. Use its actual rich validator for the reading copy. The example here is an original investigation layout. No upstream runtime is shipped with the article.

From the archive root, use Node 20+ and a dedicated checkout of [htmlify](https://github.com/zakelfassi/htmlify) at the tested revision. Reuse an existing checkout at this revision if available. No package install, agent hooks or additional services are needed.

~~~sh
HTMLIFY_DIR="$(mktemp -d)"
git clone --quiet https://github.com/zakelfassi/htmlify.git "$HTMLIFY_DIR"
git -C "$HTMLIFY_DIR" checkout --quiet --detach 3a8543b3ed651e583f052e96e81e017d7ad9c883
NOTE=.agents/skills/research-notes/examples/agentteams-retry.html
node "$HTMLIFY_DIR/bin/htmlify-answer.js" --validate "$NOTE" --profile rich
~~~

Set NOTE to the actual reading copy for each investigation. Resolve validation errors and inspect warnings. If the validator is unavailable, report the missing check and continue with independent review. It checks document constraints and cannot check the argument.

- Parse the SVGs as XML. Inspect the rendered page at 320, 390, tablet and desktop widths in light and dark themes. Check label bounds, arrow direction, reading order, navigation, keyboard disclosures and print output. Open offline and verify no load-time network requests.
- Read the opening and diagrams in 30 seconds. Can a reader name the object, the point where the outcomes diverge and what remains unknown? Read the plain article without interaction. Fix either version if a link, hover, image or folded section hides a necessary step.
- Carry the argument into both site languages and the Wiki. Use local SVG sources, numbered steps and Markdown tables. Check stable IDs, captions, links, quantities, controls, the Paper summary and the intended research map category. Give the author the reading copy when useful. Keep drafts out of the public tree. Follow [site-publisher](../../site-publisher/SKILL.md) for an authorized publication.
