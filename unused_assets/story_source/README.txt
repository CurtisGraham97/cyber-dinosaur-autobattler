The pictures in assets/story, staged and photographed in Godot from the game's own models.

kit.gd            ground, sky, light, props and posed dinos, and the ink outlines
shots_boss.gd     the 21 bosses          boss_<world>_<1 to 7>
shots_beats.gd    openings, lost runs, Mother, endings
shots_mystery.gd  the 12 mystery stops   mystery_<id in mystery.gd>
shots_win.gd      winning online         win_<side, as in Unit.SIDE_COLORS>
shots_back.gd     empty battlefields for the pages after a fight   back_<biome>_<won or lost>
shots_fall.gd     three bosses just after they fall   fall_<world>_<1 to 7>
shoot.gd          takes them

To make them again, copy the game somewhere else, copy these scripts into its top folder, run
the import once, then:
    godot --path <copy> --audio-driver Dummy --resolution 64x36 -s res://shoot.gd -- <folder> [name ...]
A folder with "draft" in its name gives small quick ones as PNG. Otherwise they are 1920x1080 WebP.

Rules: no humans in the art. The left 46% stays calm for text, and nothing that matters is in the
top 90 of 720. Story pictures use the base skins and win pictures the team paint. Before Mirefall
nothing shows who M. is.
