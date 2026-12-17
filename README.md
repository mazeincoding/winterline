# Winterline

An animated Christmas railway for T3 Code. A red steam train crosses a fixed bridge while the camera travels east through three winter scenes. The chat palette follows the sky from blue to cranberry to pink.

![Nutmeg Express passing through the snow at dusk](docs/valley.jpg)

**[Download the theme](https://github.com/mazeincoding/winterline/releases/latest/download/Winterline-Theme.zip)** · **[Download the video edition](https://github.com/mazeincoding/winterline/releases/latest/download/Winterline-Video.zip)**

| Edition | What you get | Setup |
| --- | --- | --- |
| Theme | Three scenes, moving sprites and matching UI colors | [Install two theme files](docs/INSTALL.md) |
| Video | Everything above with 1080p60 playback, a smooth Ferris wheel, waving Santa, wind on the balloons and an interval control | [Windows custom frontend](docs/VIDEO.md) |

Choose one download. The video ZIP includes the standard theme as its fallback. T3 Code itself is not included.

## Change the timing

In video mode, press **Alt + Shift + W**. Enter minutes or seconds and choose **Save**. The current scene restarts and the preference stays on this device. The default is **15 minutes per scene**, including five seconds of travel. Try 10 seconds for a quick tour.

For the standard edition or a different default, run `python build.py --seconds 300` for five minutes per scene and install the new theme ZIP from `dist/`. The builder only needs Python 3.9 or later.

## The route

**Nutmeg Express** passes through an alpine valley. **Cinnamon Court** brings a lantern festival and a giant illuminated Santa. **Starlight Carnival** closes the loop with a carousel and Ferris wheel. The camera always moves right.

![Cinnamon Court](docs/court.jpg)
![Starlight Carnival](docs/carnival.jpg)

## Development

- [Build and test](docs/DEVELOPMENT.md) explains the renderer, Blender scripts and release inputs.
- `themes/` holds the palette, CSS and sprite sheet.
- `frontend/` handles local video playback, color synchronization and preferences.
- `installer/` creates an optional custom frontend using the locally installed T3 client.
- `blender/`, `animation/` and `renderer/` contain the modeling scripts, scene artwork and GPU compositor.

Winterline is an independent project. Review the player and installer before trusting a custom frontend.
