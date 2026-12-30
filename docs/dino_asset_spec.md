# Dino asset spec

How a dinosaur must be delivered so the game can load it without special cases.

## Files

- Game model: `assets/models/<id>/<id>.glb`. Models the game does not load, such as the `*_base` and `*_rigged` folders, are in `unused_assets/models/` and stay as they are.
- Mechanical stages: `assets/models/<id>/<id>_tier1.glb`, `_tier2`, `_tier3` and `<id>_mech.glb`. The game shows them in place of the living dino as it is fitted out: one stage for each attachment or upgrade, and the full machine from the fourth on (`STAGES` in `scripts/figure.gd`). They need the same size, bones and clips as `<id>.glb`. Their sources are in `unused_assets/models/<id>_mech/` and `mech_tiers_source/`. Import their textures with compression mode "VRAM Compressed", high quality on, and "Normal Map" on for the normals, or they fill the graphics card.
- Sources (blend, build scripts, textures): `assets/models/<id>/source/`, containing an empty `.gdignore`.
- Preview renders: `assets/concept/<id>/`. Git ignores them, so they stay on the PC that made them.
- `<id>` is one of: `compy raptor ankylo stego ptera dilo pachy trike spino brachio trex`. The Utahraptor is `raptor`.

## Model

- True size in metres, on the same scale as the 12 m T-rex. The game scales it to fit a hex.
- Exported glTF: faces +X, Y up, feet at y = 0, hips roughly above the origin.
- Same cel/ink style as `trex_base`. No weapons or armour attachments modelled in; the dinosaur's own natural armour is fine.
- Budget: 50,000 triangles or fewer, one skinned mesh if practical, textures 2048 px or smaller and embedded in the .glb.
- Exactly one armature. Deform bones only in the export.
- A non-deforming bone called `mount_weapon` on the upper back, following the chest or spine, with clear space above it. The game attaches weapons there.

## Animation clips

30 fps, in place (no root travel), named exactly as below. Bake IK before export.

| Clip | Loops | Length | Notes |
|---|---|---|---|
| `idle` | yes | 2-4 s | Breathing, small head and tail movement |
| `walk` | yes | 0.8-1.6 s | Feet should not slide. For `ptera`: flying |
| `attack` | no | 0.8-1.5 s | Natural attack (bite, tail swing, charge, spit). Impact at 50% of the clip |
| `shoot` | no | 0.6-1.0 s | Braces and recoils from the back-mounted weapon. Fires at 30% of the clip |
| `hit` | no | 0.4-0.7 s | Flinch |
| `death` | no | 1.5-2.5 s | Ends lying still; the last frame is held |

Looping clips must have matching first and last frames. Non-looping clips except `death` start and end in the `idle` pose.

## Check before calling it done

1. Re-import the exported .glb into an empty Blender scene. Confirm the clip names, facing, scale and `mount_weapon`.
2. Render each clip at several frames and look at them. Check for broken skinning, floating or sinking feet, and parts passing through each other.
