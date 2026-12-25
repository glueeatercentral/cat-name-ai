# Cat Name AI

A tiny neural network that invents cat names, built to run on a Nintendo Entertainment System **inside an unmodified copy of Super Mario Bros.**

**[Try it in your browser](https://glueeatercentral.github.io/cat-name-ai/)** (any phone or computer, nothing to install)

**[Watch it run inside Mario](https://glueeatercentral.github.io/cat-name-ai/video/cat_name_ai.mp4)** (the glitch hits at about 1:04, the AI starts at about 1:22)

## How it works

1. A precise set of moves in World 1-2 makes the game run controller input as code.
2. Button presses on both controllers type a 1,792-byte program into the console's 2 KB of memory.
3. You type the first letters of a name. The network looks at the last 4 letters, picks the next one, and repeats until the name is done.

Once it is loaded, everything happens on the NES. The network has 26 hidden neurons and 1,728 four-bit weights. The browser page uses the same weights and integer maths, and gave identical names in 3,000 out of 3,000 test cases.

## Good to know

- It has only been run in an emulator, not on a real NES.
- It learned from 1,761 names. About 86% of what it makes up is not on that list, though it repeats itself.
- There is no word filter. Very rarely it spells something offensive by accident.

## The Mario version (optional)

`mario/` has the version that runs inside the game. It needs an Apple Silicon Mac and your own copy of the ROM, which is not included, at `~/Downloads/Super Mario Bros. (World).nes`. Then run:

    python3 mario/play.py

`mario/source/` has the 6502 assembly, the training code and the loader. These are working files, and some scripts expect the original folder layout. `mario/emulator/` is the small wrapper around the emulator.

## Credits

- Glitch: RiledDragon, using Claude Opus 5.6. World 1-2 version by Lysenko; World 1-2 inputs from Megaforce's video.
- Emulator: [tetanes](https://github.com/lukexor/tetanes).
- Network, NES code and this page: made with Claude Code.

Not affiliated with Nintendo.
