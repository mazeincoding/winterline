# Video edition for Windows

Install the two theme files first (README.md in the ZIP). This edition needs Python 3.9+, T3 Code with **Use Custom Frontend**, and H.264 playback. Tested with Windows Nightly 0.1.17-nightly.20261216.6329. Different archive layouts may need an updated builder.

**Trust matters.** A custom frontend and future edits to it can access your connected environments and run commands with your permissions. Inspect build_frontend.py, winterline.js and winterline.css. Use a private local folder and approve only code you trust.

1. Extract the entire video ZIP. Open a terminal in the folder containing build_frontend.py.
2. Run `python build_frontend.py`. No Python packages are needed. The script copies the web client out of your installed server.asar, adds local video assets, and prints the output folder. It leaves the original installation alone. If needed, supply `--resources` with the full path to T3's resources directory. Use `--out` with a new folder for another build.
3. Press **Ctrl + K** in T3 and select **Custom frontend → Configure**. Paste the output folder path and review the prompt before choosing **Trust and Use**.
4. Select **Winterline - Festival** in dark mode. Press **Alt + Shift + W** to set the time per scene. Save restarts the current stop. The setting persists on this device. A full reload starts the route from the beginning.

The interval includes a five-second move. Short settings are useful for previews. Choose multiples of 90 seconds for seamless joins. Other settings can jump in the moving details when the travel clip begins. Playback pauses when the window is hidden. Missing media or reduced-motion preferences leave the regular animated theme in place. Choose a static T3 theme to stop motion entirely.

To undo, choose **Restore Bundled Frontend** from View or the command palette before removing your build. Switch themes to remove the wallpaper. Rebuild from the new installed client after a T3 update. The separate copy does not update automatically. Do not redistribute that copy.
