Team colours ("Warpaint") for the dinos, used in online battles. Run both with:
  blender -b --factory-startup -P <script> -- <args>

bake.py      where every texel of each skin sits on the body (see its first lines for arguments)
warpaint.py  <bake.py's folder> <out folder> <ids, comma separated>
             makes <id>_paint.png and <id>_mech_paint.png, which go in assets/models/<id>/.
             Import them as VRAM compressed, high quality, with mipmaps.

One map does for all six teams: scripts/team_paint.gd mixes the colour in. The tier models share
the layout of the base and mech ones, so they need no maps of their own. If a dino's texture
layout changes, run both again for it.

patch/  the game's side of it, as delivered.
trial/  the three styles first tried on the T-Rex.
