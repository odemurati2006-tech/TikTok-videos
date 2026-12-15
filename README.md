# TikTok-videos
Automatische Render-Pipeline für Story-Videos im Block-Stil.

- `blender/lib.py` – Bausteine (Figuren, Häuser, Bäume, Licht)
- `blender/scene_*.py` – einzelne Szenen
- `.github/workflows/render.yml` – rendert auf GitHub Actions (Blender 4.2, Cycles CPU, 5 Teile parallel) und legt das Video im Branch `renders` unter `out/` ab
