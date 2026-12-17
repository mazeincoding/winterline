# Build and test

Run commands from the repository root. The theme ZIP needs only Python 3.9 or newer.

~~~sh
python build.py --seconds 900
python -m unittest discover -s tests
node --test tests/timing.test.cjs
~~~

## Render the video edition

Download Winterline-Render-Inputs.zip from the matching GitHub release. Copy its frames and film folders into the repository root. The input archive contains intermediate Blender renders and motion data, with no T3 client. These large assets stay out of Git.

The tested renderer uses Python 3.14, ModernGL with OpenGL 3.3, and an FFmpeg build with h264_nvenc on an RTX 4070. A compatible NVIDIA GPU and driver are needed for these encoder settings. Install the dependencies in a virtual environment.

~~~sh
python -m pip install -r requirements.txt
python renderer/render.py 0 test
python renderer/render.py 0
python renderer/render.py 1
python renderer/render.py 2
python renderer/split.py
python build.py --video --inputs
~~~

The three files in dist are the theme, video package and optional artist inputs. The builder prints SHA-256 checksums. The standalone theme uses a checked-in sprite sheet. Re-encoding video does not update that sheet.

To test playback with the built segments, install Playwright for Python and run `python tests/playback.py` with Edge installed. The test serves a simulated conversation via intercepted requests, changes the timer, reloads, and checks all three color transitions.

## Timing

Each station has 90 seconds of stationary animation and a five-second eastbound departure. The renderer shoots departure at the same phase as seconds 85 through 90 of the stationary loop. The player repeats five-second fragments, using the departure for the final fragment of each interval. The default 900 seconds therefore consists of nine full loops, 85 more seconds and the departure. The palette uses video media time and a separate CSS timeline. The fixed bridge and train are independent of camera motion.

## Art sources

The Python files in blender are procedural scene sources for Blender 5.1 and Cycles with OptiX. Run them with the repository as the working directory. Use a disposable checkout when changing them because they write new renders to frames and film. Start with the extracted artist inputs. Those include the connecting strips and sky passes that the individual modeling scripts do not regenerate.

| Command after `blender -b -P` | Output |
| --- | --- |
| `blender/railway.py -- plates` | Distant railway, towns and snow path |
| `blender/retirepark.py -- town` | Carnival and market scenery |
| `blender/retirepark.py -- santa` | Base light sculpture |
| `blender/retirepark.py -- path` | Foreground without moving balloons |
| `blender/soft.py -- santa` | Shoulder poses for the gentle wave |
| `blender/gentle.py` | Balloon tether simulation |
| `blender/lamplit.py -- walk` | Reindeer gait |
| `blender/lamplit.py -- parts` | Train and sleigh |
| `blender/garland.py` | Glass bulbs |
| `blender/ride.py` | Ferris wheel poses and ride.blend |

Run `blender -b ride.blend -P blender/wheel60.py` to fill missing wheel subframes. This step skips existing subframes. After changing scenery, run `python renderer/plates.py` before rendering the videos. The compositor uses the saved sky textures and the lantern paths in animation/lanterns.svg. The other SVGs are the original artwork for the sky and snow.
