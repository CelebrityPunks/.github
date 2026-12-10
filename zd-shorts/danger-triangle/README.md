# "Why you should never pop a pimple here" (vertical Short, 36.6 s)

3D-animated explainer in the style of short "what happens if / this is why" videos. Original script and characters.

Rebuild: `python3 gen_vo.py` (Kokoro voice) -> copy `timing.json` into `web/` -> `node render.mjs` (three.js in headless Chromium) -> `python3 mix.py` (SFX + music + mux).

Facts (stated as "rare but real"):
- Danger triangle and its venous link to the cavernous sinus: https://en.wikipedia.org/wiki/Danger_triangle_of_the_face
- "Valveless" facial veins is disputed (valves found, Zhang & Stringer 2010), so the script does not claim it.
- Cavernous sinus thrombosis, rare, almost always fatal before antibiotics, ~10-15% mortality now: https://www.ncbi.nlm.nih.gov/books/NBK448177/ , https://www.merckmanuals.com/en-ca/professional/eye-disorders/orbital-diseases/cavernous-sinus-thrombosis
- three.js (MIT), Montserrat (OFL). Sound effects and music synthesised in mix.py.
