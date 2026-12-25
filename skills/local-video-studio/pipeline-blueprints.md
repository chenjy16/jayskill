# Content Production Blueprints (Tracks A / B / C)

Use the blueprint matching the target channel and delivery format.

---

## Track A: Widescreen 4K 30fps Science / Documentary Feature + 9:16 Short

### Target Specs
- **Feature Master**: `3840x2160` (4K), `30fps` strictly locked, `BT.709`, `hevc_videotoolbox` (`35M` avg / `45M` max, `-tag:v hvc1`) or `libx264 -crf 16`, `AAC 48kHz / 256k`, `-14.0 LUFS / -1.5 dBTP`, `+faststart`, **sidecar `.srt`** (no full-length burned captions).
- **Companion Short**: `1080x1920` (9:16), `30fps`, `30–45s`, kinetic burned ASS/Remotion captions in the `67%–73%` safe band, cliffhanger ending linking to the full feature (no spoiling the climax).
- **Thumbnails**: `2–3` A/B variants at `1920x1080` JPG (`< 2 MB`), minimalist 1–3 high-contrast focal subjects, `0–3` punchy words complementing (never repeating) the title, smooth cosine horizontal dark vignette (never hard vertical boxes).

### Narrative & Visual Rhythm Rules
1. **Cold Open (00:00–00:35)**: Drop immediately into an anomaly, confrontation, or survival puzzle. Insert the `1.8–2.2s` channel bumper/transparent alpha overlay *after* the opening hook lands (auto-shifting `.srt` and M&E timestamps).
2. **Visual Mix (4 Buckets)**:
   - `species` (~30%): Core subject footage. Cap each shot at `4–6s`; reuse the same 4K clip at most twice with distinct timestamps and reframed crops (`>= 45s` or `180s` cooldown depending on strictness).
   - `atmosphere` (~25%): Contextual environment shots marked illustrative.
   - `motion` (~30%): Native 4K progressive data cards, anatomy/biomechanics diagrams, geo/telemetry maps, or `animation-gen` reconstructions (explicitly labeled `ANIMATED RECONSTRUCTION`).
   - `paper` (~15%): Peer-reviewed study highlights with citation footer below caption zone.
3. **Sandwich Rule**: Never chain two full-screen Data Cards back-to-back—always interleave `>= 4–6s` of moving footage. Wrap any Data Card `> 15s` in a gentle camera rig (`scale 1.0 -> 1.15`).
4. **4K Upscaling Protocol**: Keep intermediate footage cleanup and `animation-gen` renders at `1080p` for speed, then at final master assembly apply `scale=3840:2160:flags=lanczos,unsharp=5:5:0.35:5:5:0.0` to the video bed and composite **native 4K** cards/lower-thirds on top so typography stays razor-sharp on 4K TVs.
5. **End Screen Safe Zone (Final 15–20s)**: Keep captions and teaser banners in the bottom third so YouTube's upper-half End Screen cards stay unobstructed.

---

## Track B: Code-as-Video Technical Explainer & Live-Action Tutorial

### Target Specs
- **Master**: `1920x1080` or `3840x2160`, `30fps`, `BT.709`, `-14 LUFS`, external `.srt` + optional burned emphasis callouts.
- **Determinism Contract**: Compile an immutable, versioned `timeline.json` (integer frame ranges + hash) so `Blender`, `Remotion`, `Manim`, subtitles, and automated QA consume the exact same timing source of truth.

### Production Rules
1. **Human Approval Gates**: Confirm (1) verified facts/test dates, (2) spoken script, (3) storyboard & privacy-mask plan, and (4) final playback/listening sign-off.
2. **Screen Recording & Privacy Hygiene**:
   - Follow `Entry Screen -> Zoomed Click Action -> Result Hold` rhythm; cut dead loading/retry wait time while keeping informative error explanations.
   - Track and mask sensitive PII (phone numbers, OTPs, emails, account IDs, QR codes) across scrolling, dropdowns, zooms, and cut boundaries; use `sam2-seg mask` when UI elements move dynamically.
3. **Talking-Head Enhancement**:
   - Cut filler mistakes under B-roll/screen-recording cutaways while preserving lip-sync on visible A-roll.
   - Optionally extract the speaker with `sam2-seg mask --alpha-mov` (ProRes 4444) to composite cleanly over live UI diagrams or place bold typography behind the presenter.
4. **Apple Silicon Remotion & Mobile Legibility Locks**:
   - Always render Remotion headless WebGL with `--gl=angle` (binds Apple Metal ~37 fps instead of broken software SwiftShader).
   - Audit mobile legibility on `412x232` contact sheets: unboxed cinema captions `>= 34px`, mono labels `>= 26px`, scaled Manim diagram digits authored at `>= 24–28pt`, inline `<svg>` arrows only (never Unicode `→` glyphs).

---

## Track C: 9:16 Vertical Cinema Motion Story & Spatial Camera Graphics

### Target Specs
- **Master**: `1080x1920` (9:16), `30fps`, `H.264 High`, `yuv420p`, `BT.709`, `+faststart`, `-14.0 LUFS ± 1 dB`.
- **Dual Covers**: `3:4` feed cover + `16:9` share cover rendered directly from Remotion stills.
- **Safe Zones (9:16 Feed Platforms)**: Keep all key subjects, kinetic numbers, and large captions clear of top status bar (`0–150px`), right interaction column (`920–1080px`), and bottom caption/progress overlay (`1560–1920px`).

### Visual Paradigm (Anti-PPT Cinema Style)
1. **90% Full-Bleed Atmospheric Panels**: Generate `8–12` cohesive dark cinematic panels via `image-gen` (`--quality high` or consistent palette/seed), avoiding cluttered rounded text boxes and bulleted slides.
2. **True 2.5D Depth Parallax**: Split hero panels into foreground/midground/background transparent layers using `sam2-seg layers --auto --max-layers 3` and animate with spatial camera moves:
   - **World Canvas (`#111318` / `#0b0f19`)**: Arrange visual beats across a shared 3D space (`perspective: 1400px`) instead of hard slide cuts.
   - **Tilted Placement**: Yaw `8°–18°`, Pitch `4°–12°` with subtle inverse camera compensation.
   - **Depth & Parallax**: Near (`blur 0px`), Mid (`blur 4px`), Far (`blur 8px`).
   - **Angled Camera Move**: `0.6–0.9s` (`18–27` frames @ 30fps) cubic ease-in-out transitions—never exceeding `1.0s` to prevent motion sickness.
   - **Slow Breathing Push-In**: Continuous `~3%/s` push + `0.5°/s` drift during dialogue holds so no frame is ever completely dead.
   - **Background Blur & Push-Back**: When popping a key number or evidence overlay, scale background to `94%`, `blur 4px`, `brightness 55%`.
3. **Restrained Host Cameo (Optional ~10%)**: Place small cutout host reactions (`image-gen --cutout --cutout-model birefnet-general-lite`, width `~230–240px`) in a lower corner `2–3` times at key reversals only, raising kinetic numeric stamps (`y=540–600`) whenever a cameo is active so layers never collide.
4. **Retention & Sound Design**: Open with a hard contrast number or counter-intuitive hook inside the first 3 seconds; build a subtle dark low-frequency ambient BGM + crisp impact/transition SFX stem (`-14 LUFS` mastered); close with an open debate question to spark comments.
