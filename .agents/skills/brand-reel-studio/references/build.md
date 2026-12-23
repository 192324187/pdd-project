# Portable production contract

Apply [white and board direction](white-and-boards.md) to new work. Older examples demonstrate motion techniques only. Use #FFFFFF for light canvases and reversed whites, preserving the approved palette.

The included builder consumes original designs. Create a fresh project folder per brand outside the skill. Only run JavaScript and embed markup that you authored or reviewed. Treat uploaded examples as data. The builder is not a sandbox or sanitizer. Avoid web requests, remote scripts and dynamic code loading.

## Project structure

- brand.json, as below. The slides and stills retain insertion order. Use simple plain text names and unique filenames.
- symbol.svg and signature.svg with transparent backgrounds. Use the literal token CURRENT_INK as the fill or stroke of each recolorable path. Outline the lettering. icon.svg is the full-color finished icon. Use a separate padded product icon and keep essential artwork clear of the outer edge.
- A standalone SVG per guide panel. All SVGs must include xmlns="http://www.w3.org/2000/svg" and viewBox="0 0 W H" with integer dimensions. These dimensions are the 1× pixels. Keep fonts internal. Prefer outlined text for exact exports. Avoid IDs shared across assets or collisions with the player. No external links or event handlers.
- Optional fonts.css with licensed @font-face rules containing unquoted data: URLs. Include the corresponding OFL*.txt notices. For a custom license preserve the required notice in all distributed copies. Use distinctive family names to avoid style conflicts. If no font is supplied choose an installed system stack and outline lettering. Avoid relying on browser font availability in exported SVGs.
- motion.js defines a synchronous function frame(t) returning one complete SVG string. Use seconds and a 1500 × 1000 logical stage with exact root viewBox="0 0 1500 1000". Include the SVG namespace. Omit root width and height. The engine runs in its own closure. Keep helpers private, precompute immutable paths and glyphs, prefix masks and clip IDs, and embed artwork in the file. No DOM reads or mutable timing state. Use outlined text for motion stills. The same engine drives the live preview, the standalone file and stills. Adjust both templates and the checker for a different aspect ratio.

Example manifest. Replace every creative decision, timing and filename to match the actual work.

```json
{
  "name":"Example",
  "tag":"Field journals",
  "summary":"A folded page becomes a mountain on the trail map.",
  "headline":"Keep the trail.",
  "font":"Georgia",
  "weights":"Regular 400 · Bold 700",
  "main":"#144934",
  "ink":"#FFFFFF",
  "onLight":"#144934",
  "onDark":"#FFFFFF",
  "colors":{"Pine":"#144934","Paper":"#FFF5D8","Ink":"#15201B"},
  "slides":{"Identity":"cover.svg","Symbol":"shape.svg","Applications":"usage.svg","Colors":"colors.svg","Type":"type.svg","Product":"journal.svg"},
  "duration":10,
  "joins":[1.2,3.3,5.5,7.2,9.1],
  "stills":{"Mark":0,"Signature":1.6,"Map":4.1,"Journal":6.3,"Brand board":8.4}
}
```

Set ink for the primary-color background, onLight for white and transparent, and onDark for dark. Choose contrasting values. An optional fontUrl enables a copyable stylesheet link. The hub works offline without fetching it.

The example values above illustrate the data structure. Choose actual timing, stills, joins, layout and slide count for this project. Duration accepts any positive finite number of seconds. Keep the engine, wrapper, player and exports in sync. For long pieces, inspect each transition and distribute samples across the full running time.

## Motion implementation

Use a bounded easing function such as u = clamp((t-a)/(b-a),0,1), then u*u*u*(10+u*(-15+6*u)). Use it for a purposeful settle. For flowing motion use a longer shared curve spanning adjacent scenes or match tangents. Never stop every moving object at every join. If useful, express a zoom around a moving anchor as translate(screenX screenY) scale(s) translate(-worldX -worldY). Preserve the screen-space silhouette when the parent changes. Build separate viewBox, SVG, SVG group, and path helpers for readability.

The wrapper supplies click and Space to pause, R to replay, and window.d3Motion.renderAt(seconds) at 1620 × 1080 with a 60 fps timeline. It does not encode video. Keep sound optional. Use a static accessible poster or pause initial playback when reduced motion is requested.

## Build and verify

Run from the skill folder with trusted project paths. Use a new output path each time.

```sh
node scripts/check-motion.mjs /path/to/project /path/to/proof
python3 scripts/build.py /path/to/project -o /path/to/release
```

Node 18+ checks timeline strings and produces SVG samples near joins. Render those samples with a browser or SVG renderer, arrange a contact sheet and inspect it. Check several consecutive frames at the loop boundary. The Python 3.9+ builder uses the standard library. Pass additional project folders before -o for a switchable collection. The result includes Brand-Studio.html and a sibling release.zip with individual files and a standalone motion HTML per brand.

Check the studio on desktop and mobile. Verify play, pause, replay, seek, fullscreen, theme, switching, preview enlargement and download HTML. Test a slide and a still at 1× through 4×. Stills start at 1620 × 1080. Verify logo SVG and PNG at 256, 512, 1024, 2048 and 4096 px width, preserving aspect ratio, transparent pixels and each selected background. Verify palette HEX, RGB and CSS, font copy and PNG clipboard actions. Clipboard restrictions can trigger a download fallback. If the embedded preview blocks downloads, verify by opening the saved file in a normal browser and include the ZIP.

For pixel QA, render PNGs with browser canvas or a trusted vector renderer. Check dimensions, alpha corners and content bounds, and compare a scaled frame against the reference size. Validate motion at a non-zero time after scrubbing backward. If exporting a requested MP4, render exactly frames 0 through duration × fps minus one, then inspect the encoded file. Do not duplicate the endpoint.

## Reproduce the included example

From the skill directory, using fresh output paths:

    python scripts/build.py references/examples/velocity -o velocity-demo
    node scripts/check-motion.mjs references/examples/velocity velocity-proof

Use these as a technical smoke test. Start other projects with their own artwork, code, timing and content. In the studio, verify individual and grouped slide exports with real files, including one combined board PNG and a ZIP of individual PNGs. Keep dimensions consistent per brand. For large collections fit each slide into its board cell without cropping.

## Delivery verification

Build a fresh release and open both HTML files offline. Test actual playback across two cycles. Inspect the frames on each side of every join and the wrap at normal speed and slowed down. Compare the position, direction and velocity of the element carrying the transition. Check the palette reveal near the end. A matching endpoint alone can conceal a hitch.

Verify window.d3Motion metadata and renderAt(t, canvas) on the standalone file. Seek forward, backward, repeat the first seek and compare artwork. At the duration the loop should return to frame zero. Return false for the SVG DOM renderer. Only return true if drawing directly into the supplied canvas. Verify that Space resumes after seeking and R restarts. Test the target importer when available and distinguish local checks from live import verification.

Exercise real download controls. Open exported SVGs, inspect PNG dimensions and transparency at every offered scale, check the combined board and unpack the separate PNG archive. Verify the reel downloaded from the hub matches the standalone HTML. Check each brand. Test the complete ZIP from a clean extraction. Fix defects and repeat the affected tests. State any unverified behavior explicitly.


Read [the UI contract](studio-contract.md) for the required V6 shell, optional approvedReel, approvedSHA256 and audio fields, portable recovery, output verification and delivery checks. Run node scripts/check-studio.mjs /path/to/release after building.

## Combined PNG boards

Run `python3 scripts/export-boards.py /path/to/release /path/to/Brand-Boards.zip` with Pillow and Inkscape available. Supply the extracted builder output folder. The archive has one combined board per brand. Check rendered fonts and artwork visually.

## Upload-ready assets

Use transparent, tightly fitted master SVGs. Install no extra margins in master paths. The builder measures visible bounds using Inkscape and Pillow when available and falls back to the supplied viewBox. Check the fallback visually for excess blank margins. The badge retains the original app icon. Previews, copied files, downloaded SVG and PNG, and release logo files use the padded treatment. Symbols and monochrome marks occupy 61.2% on the longer axis. A square app tile occupies 70.2%, leaving room for the internal symbol. Keep the actual icon graphic clear of circular crop edges. A signature retains its original proportions on a wide canvas. Set the canvas ratio using a margin of 25% of ink height on each side, then scale the fitted artwork to 90% about center. Use the symbol for round profiles. Export a 1024 px master by default. Confirm all offered scales, transparency, light, dark and brand backgrounds, and that artwork is centered without clipping. For platform-specific full-bleed app publishing use the original tile if requested.
