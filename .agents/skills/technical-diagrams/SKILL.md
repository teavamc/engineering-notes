---
name: technical-diagrams
description: Create or review monochrome SVG diagrams and charts for engineering-notes, its GitHub Wiki, and Research Notes. Use for architecture, sequence, lifecycle, and comparison figures.
---

# Technical diagrams

Read the repository's AGENTS.md and PUBLISHING.md. Use the author's supplied material. Keep plans, observed behavior, and measurements distinct. For Research Notes, draft in Simplified Chinese and prepare the English companion. Match the labels, alt text and captions to the reading language. Reuse one SVG across languages when its labels are shared identifiers.

## Choose the visual argument

Write down the relationship the reader should be able to trace. Use a sequence diagram for ordering and call scope, a component diagram for ownership and process boundaries, a timeline for state lifetime, or aligned views for alternatives. Show how an item is created, used, and released where relevant. Label the direction and meaning of arrows. Explain any line styles. Mark proposals explicitly and avoid implying measured durations or costs without data.

## Untangle a complex figure

1. Write the claim in a sentence. Make a small working list of each actor, the state it owns, the events that change it and the evidence for each edge. Drop everything that cannot change the answer. Keep this working list out of the published note.
2. Choose one meaning for position. Use ownership lanes for a race, dependency layers for architecture, or a shared baseline for a comparison. If both a dependency graph and a runtime trace matter, draw separate views. State the arrow direction in each caption.
3. Set the shared path once. Number the few transitions the reader should follow. Carry the numbers into the prose or source walkthrough. Route secondary lines in outer gutters. Keep arrowheads off labels. Split the view at a named boundary before reducing text size.
4. Compare branches in the same order, with the same field names, scale and units. Draw the failure at the point it becomes observable. For a retry show the value read, the condition checked and which value survives. Distinguish an acknowledged write from independently read state.
5. Check every arrow against a specific revision, observation or clearly marked inference. Supply an equivalent linear account for narrow screens. See [the visual note guide](../research-notes/references/visual-notes.md) for the handoff from figures to HTML and Wiki.

## Draw

- Default to standalone SVG with an explicit viewBox, matching width and height, a title and description, and selectable text. Use native paths and shapes. Avoid embedded bitmaps, scripts, foreignObject, external fonts and dependencies.
- Use neutral grays, black and white. Prefer a white canvas, consistent alignment, legible type, small numbers of line weights, and whitespace around edges and labels. Keep the essential comparison clear at article width. Split a dense diagram when necessary.
- Use the repository's docs/figures directory. Choose stable, descriptive filenames. For new Research Notes figures, a -WIDTHxHEIGHT.svg suffix lets the reader reserve the correct aspect ratio. Keep old URLs working.
- Provide concise Markdown alt text conveying the point of the figure. Keep key conclusions in the surrounding prose. Use Markdown for ordinary data tables.

## Verify and publish

Parse each SVG as XML and inspect the rendered result at full and embedded widths. Check labels, arrows, clipping, contrast, mobile overflow, and full-size links. Verify all diagram claims against the source. When publishing, push the SVG files first and check the raw URLs before updating Wiki references. Follow PUBLISHING.md for report builds. Verify the Wiki and personal reader after publication.

## Publish diagrams with the site

- Keep one editable SVG in `docs/figures/`. Use ASCII letters, digits, hyphens and underscores in the basename. Link reports with `../../docs/figures/<name>.svg`. Use `https://raw.githubusercontent.com/teavamc/engineering-notes/main/docs/figures/<name>.svg` in Wiki Markdown.
- A new diagram or a replacement at an existing URL requires a site rebuild even if the Markdown did not change. Follow the personal site section in PUBLISHING.md as part of publishing. Handle the build and checks for the author.
- The renderer copies referenced SVGs into the deployed site's `/figures/` and rewrites article and zoom links. Leave those copies to the renderer. Include its output in the site commit. Keep the Wiki source URL available for a single fallback attempt.
- Treat failed image checks as a publishing failure. Fix the source or rendering logic, rebuild and verify the deployed site. Do not ask the author to mirror files, edit generated HTML or run the checks.
