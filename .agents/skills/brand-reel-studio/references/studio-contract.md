# Studio UI contract · approved V6 interface

The default for every complete project, even a single brand, is the exact bundled assets/studio.html shell. Generate it with scripts/build.py. Keep CSS, hierarchy, spacing, breakpoints, player, logo panel, theme, modal behavior and export controls intact. Populate the data and creative assets only. Do not improvise a simplified hub, landing page, sidebar of color chips or a row of download buttons. A user may expressly request a different UI for a specific deliverable. Preserve the canonical template for future jobs.

1. Header with Brand Studio, scrollable brand switcher and theme control. Keep the identity badge, name, industry and short summary above the workspace.
2. Motion reel and logo assets are equal-priority panels. Preserve their side-by-side desktop layout and stacked narrow layout. At 827 px the panels stack. Palette and typography belong below the galleries.
3. Preserve native playback, click, Space, R, restart, seek, time readout, fullscreen, offline HTML and current-frame PNG. Start paused for reduced motion. Sound is optional and off by default.
4. Keep the transparent checkerboard, light, dark and brand backgrounds. Show symbol, signature, app icon and black mark. Retain SVG and PNG copy and download, including 256, 512, 1024, 2048 and 4096 pixel logo widths.
5. Show named motion stills before the brand slides, with enlargement and per-item exports. Choose expressive readable still times. Prefer six essential slides at the same ratio unless the brief warrants another count. Keep individual PNG, slide SVG, clipboard, combined board, separate-image ZIP and collection exports. The template uses 1× boards, 1×–4× individual and per-brand ZIP scaling, and 1× collection ZIPs.
6. Keep named swatches, HEX, RGB, CSS variables and font specimen with copy controls. Use licensed embedded fonts and notices when available. The sample should reflect the brand’s real type. Keep the interface neutral and light by default.

## Production and recovery

Read references/build.md. Locate the complete package, including assets and scripts. In a hosted environment with no direct script access, use the authorized skill bundle or supplied ZIP and extract privately. If necessary use the portable source in references/portable.md. Never substitute a homemade shell because a helper path failed. If the files cannot be recovered, finish independent creative assets, say which dependency is missing and request the package. Never claim a UI match without the shell.

The builder checks the canonical template digest before writing. Restore the packaged file if that fails. Do not bypass this check. For each output, run node scripts/check-studio.mjs OUTPUT_FOLDER. Test real browser behavior separately. Open the saved file offline at a wide desktop size, 827 px and a narrow phone size. Check all controls, names, themes, content overflow, logo contrast, PNG alpha, SVG standalone rendering, grouped exports, real download names and ZIP contents. Test at least two loops, backward seeking, frame capture and switching brands during playback. Test clipboard fallback. Report exactly what was and was not verified.

For UI-only revisions, keep the approved source and downloadable HTML unchanged. Provide approvedReel as a relative HTML path and approvedSHA256 as its lowercase SHA-256 in brand.json alongside the same reviewed motion.js and duration. Compare the studio frame against that HTML at multiple times. The digest validates the selected file, not whether its animation matches the engine. Optional audio is a project-relative .wav or .mp3 file specified in the audio field. It must be authorized and match the loop duration. Keep it synchronized with the same visual timeline. Never add sound automatically.

The V10 shell retains the approved layout and uses padded logo exports. Never reapply padding to existing exports. Use the original logo masters for each new build.
