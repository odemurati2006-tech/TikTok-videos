# Iglu-Video (Blender-Projekt, 73 s, 1080x1920, 24 fps)
**Alles rendern:** `auftrag.txt` ändern und auf den Branch `claude/cool-feynman-qir10k` pushen. GitHub Actions rechnet dann mit 40 Jobs und legt das MP4 im Branch `renders-iglu` unter `out/` ab.
- Vorschau: `groesse=0.25 spp=6 schritt=2 szenen=alle name=vorschau`
- Full HD: `groesse=1.0 spp=16 schritt=1 szenen=alle name=final`

**Lokal:** `pip install bpy==5.3.1 numpy scipy` (Python 3.13), `python3 holen.py` (Poly Haven, CC0), Standbilder mit `./stills.sh .3 10 3:25,75 16:95` (Szene:Bilder)

- `scene.py` Grundszene, `film.py` Szenen 1 und 3–16, `clip.py` Szene 2 (Einsturz, Simulation gebacken in `sturz.npz`), `dog.py` Hund, `ton.py` Geräusche und Musik (selbst erzeugt)

Hund: „Dog (Jack Russel)“ von OpenGameArt, CC0.

**Stimme:** `stimme/adam.mp3` (ElevenLabs Adam, 505 Credits, von Ode freigegeben). `python3 ton.py ton.wav && python3 stimme.py ton.wav mix.wav` legt die Sätze auf die Szenen; danach `mix.wav` mit ffmpeg unter das Video legen.
