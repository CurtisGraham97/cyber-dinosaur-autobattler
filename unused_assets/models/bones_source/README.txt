Builds the skeletons that dinosaurs leave behind when they die: assets/models/<id>/<id>_bones.glb

bones.py  spino brachio stego ankylo raptor dilo pachy ptera compy (body plans in SPEC)
base.py   shared parts, and the original trex and trike skeletons

blender -b --factory-startup -P bones.py -- <game folder> <output folder> stego_export,stego_side,stego_dead 60

Each skeleton lies as the dino does at the end of its death clip, so rebuild it if that clip changes.
All mechanical stages of a dino share the one skeleton. The limit is 50,000 triangles, outline included.
