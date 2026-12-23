# White surfaces and brand boards

Read before drawing any board, programming a reel or revising an approved design. Apply explicit user direction first. Review the packaged [motion examples](examples/white-motion.png) and [board contact sheet](examples/white-boards.png) as examples of decisions. Create original artwork for new work. Never insert these reference brands into a new deliverable.

## White is a role

Use #FFFFFF at full opacity for the neutral light canvas, light negative space, knockout lettering and reversed white marks. This includes motion, stills, titles, logo patterns, type posters and individual exported slides. Avoid a pale wash sampled from the primary, ivory whites, translucent white over color, and warm or cool near-white substitutes. Leave transparent assets transparent. Preserve deep backgrounds and solid primary fields. Put bright brand color against white or set white type against a suitably dark solid field. Check the actual artwork for contrast at the small gallery size. Switch to approved dark ink if white cannot be read on a light primary.

Treat an approved primary, secondary, dark ink and palette values as locked. Use the actual approved colors, including intentional light swatches. A saturated yellow field like Syncut, a colored paper stock, a metallic reflection, a status track or a material shadow is meaningful. Keep those details. Do not turn a white correction into global saturation, a neon recolor, a new black or a new palette. Solve muddy contrast first through the adjacent surface and the hierarchy of type.

Use named tokens in the source. For example:

    const paper = '#FFFFFF', reverseInk = '#FFFFFF'
    const palette = approvedColors
    const canvas = isDark ? palette.ink : paper
    const lettering = isDark ? reverseInk : palette.primary

Use the color convention of the renderer. If it prepends a hash, pass six digits. Keep the light accent token separate even if its old value was also used as a background. Change literal and inherited fills, strokes, SVG masks and animated transitions by role. Preserve swatch labels and original HEX, RGB and CSS data. Do not replace all occurrences of a tint across a file.

The reference KICKLINE has #ED4219 lettering on #FFFFFF and #FFFFFF lettering on #141B20. The blue bitburrow symbol remains #154BD9 on white. These are tests of how to preserve a palette, not defaults for other brands.

## Compose a useful set

For a full identity start with six equal-size, independent SVG slides in this order. Use 1500 × 1000 when no other ratio is specified. Keep the same ratio across a collection. Adapt only where the brief or an approved direction calls for it.

1. **Identity.** Place the approved signature optically on white. Preserve clear space and original proportions. Use an approved signature field if integral to the brand.
2. **Contrast.** Demonstrate positive and reversed use at comparable scale. White can be the mark itself. Assess negative space, fine lines and thumbnail legibility.
3. **Repeat pattern.** Develop a graphic surface from multiple instances of the actual mark. Use intentional spacing, rotation, rhythm or crops. Keep this and the color board when revising the type or application. A pattern belongs on a board even when repeating logos would be wrong for the film.
4. **Color.** Give the actual swatches enough area to compare. Show correct names and HEX, a contrasting mark, and legible values. Keep any approved light tint here, including when the neutral canvas changed to white elsewhere.
5. **Type in use.** Design a mini campaign poster around a short, meaningful line in the brand’s actual font. Vary composition, breaks, tracking, angle and hierarchy to suit its voice. Credit the family and weight discreetly. Check real glyph bounds, ascenders, descenders and italic overhang. A plain alphabet belongs in the studio specimen. Avoid repeating a generic type card across brands.
6. **Application.** Show one credible use at a convincing scale. Fit the logo to the physical surface or user action. Keep geometry coherent across folds, joins, edges and shadows. Use depth, texture or highlights when they explain the material. Cards are appropriate for a race pass or a cloud drive interface. Select other surfaces for other categories.

In the approved collection Miette used a folded bakery bag, Tidelit an arched suite sign, ORSEL a foil jewellery box, pawlo a collar tag, Furrow a family of produce tins, Syncut a record and sleeve, PLINTH dimensional facade lettering, and Lumoop a learning tote. KICKLINE and bitburrow kept their purposeful cards. Match this variety of thinking without prescribing one object per industry.

## Revision and export

- Scope the change first. A slides-only edit leaves the approved reels byte-identical. A reels-only edit leaves the board artwork alone. If asked to apply the same rule to both, update the standalone films, embedded engines, stills, slide sources and downloads together. Regenerate any requested ticker using the same corrected source. Keep ticker cells proportionally clipped, with no mirrored edge strips.
- Compare the old and new versions at matched timestamps. Check at least one light frame, one reverse frame, a palette beat, transitions and the loop boundary. Sample solid interior pixels away from antialiasing. White must read RGB 255,255,255. Compare the primary and dark values to the approved originals. Keep a visual before/after proof for review. Avoid attributing an upload color shift to encoding without examining the uploaded output.
- Render the full board and inspect the type and application together at their intended sizes. Check seams, overlaps, missing fonts, small values, corner alignment and shadow clipping. Repeat for the exported PNGs. Copy and zoom should show identical art.
- Keep the approved studio shell and its regular export controls. If asked for all PNG boards together, deliver a single ZIP containing one combined PNG per brand. Six 1500 × 1000 slides in two columns with 24 px gutters and margins make one 3072 × 3096 board. Separate slide ZIPs and the collection overview are different deliverables.
- Use the project SVGs and scripts/export-boards.py after building for this ZIP. It requires Pillow and Inkscape. If unavailable, render each board with the studio’s own board export, collect those PNGs and verify the archive. Verify names, brand count, dimensions and all six slides per file. Provide the final ZIP when requested.
