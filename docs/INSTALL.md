# Install Winterline

Use the extracted ZIP for either edition. T3 must support custom themes. Start with dark mode.

1. Copy **winterline-festival.json** and **winterline-festival.webp** together into the themes folder on your T3 server, normally `~/.t3/userdata/themes`. On Windows you can paste `%USERPROFILE%\.t3\userdata\themes` into File Explorer. Keep both names unchanged. Back up files with the same names before replacing them.
2. In T3, open the command palette and select **Change theme** then **Winterline - Festival**. Restart T3 if the theme is not listed.
3. Switch to another theme to turn it off.

If you use a different T3 home, ask your T3 agent for the themes directory. Web and desktop themes do not apply on mobile.

The theme edition uses CSS and a sprite sheet. It defaults to 15 minutes per stop with a five-second camera move. To choose another interval, build from the repository with `python build.py --seconds 300` and install the resulting ZIP. Use a multiple of five seconds from 10 to 86400.

The video edition adds a player to a local copy of the desktop interface. Follow VIDEO.md in the video ZIP to enable it.
