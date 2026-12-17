import json, sys, subprocess, re, time

import moderngl as gl
from actors import bloom, radiance, lights, ride, stag, trainat, read
from pathlib import Path
import numpy as np
from math import pi, sin, cos
from PIL import Image, ImageDraw, ImageFilter
from functools import lru_cache

start = time.time()
ctx = gl.create_standalone_context()
W, H = 1920, 1080
fb = ctx.simple_framebuffer((W, H), components=4)
fb.use()
ctx.enable(gl.BLEND)
ctx.blend_func = gl.ONE, gl.ONE_MINUS_SRC_ALPHA
program = ctx.program(
    vertex_shader="""#version 330
uniform vec4 rect;
out vec2 uv;
void main(){
 uv=vec2(gl_VertexID%2,gl_VertexID/2);
 gl_Position=vec4((rect.xy+uv*rect.zw)/vec2(800.,450.)-1.,0.,1.);
}""",
    fragment_shader="""#version 330
in vec2 uv;out vec4 outColor;
uniform sampler2D img,other;uniform float frac;uniform vec4 tint,offset;
uniform vec3 a,b,c;uniform int mode;
void main(){
 if(mode==1){
 float t=uv.y;vec3 color=t<.29?mix(a,b,t/.29):t<.53?mix(b,c,(t-.29)/.24):mix(c,vec3(.91,.66,.71),clamp((t-.53)/.27,0.,1.));
 outColor=vec4(color,1);return;}
 if(mode==2){float f=clamp(1.-length((uv-vec2(.63,1.06))/vec2(.84,1.41)),0.,1.);outColor=vec4(tint.rgb,1)*f*tint.a;return;}
 vec4 v=texture(img,offset.xy+uv*offset.zw);
 if(mode==3)v=mix(v,texture(other,uv),frac);
 outColor=v*vec4(tint.rgb,1.)*tint.a;
}""",
)
program["other"].value = 1
vao = ctx.vertex_array(program, [])


def texture(im):
    tex = ctx.texture(im.size, 4, im.convert("RGBa").tobytes())
    tex.filter = (gl.LINEAR, gl.LINEAR)
    return tex


def load(n):
    if n == "front":
        plate = Image.open("film/windfront.png").convert("RGBA")
        Santa = Image.open("film/soft00.png").convert("RGBA")
        Santa = radiance(Image.blend(Santa, bloom(Santa), 0.12), 0.41)
        yy, xx = np.mgrid[0:480, 0:540]
        weight = np.clip(
            np.minimum(np.minimum(xx / 24, (539 - xx) / 42), (479 - yy) / 39), 0, 1
        )
        plate.paste(Santa, (1960, 416), Image.fromarray(np.uint8(weight * 255)))
        plate.paste((0, 0, 0, 0), (2080, 531, 2260, 738))
        return texture(plate)
    return texture(Image.open("film/" + n + ".png").convert("RGBA"))


assets = {
    n: load(n)
    for n in [
        "front",
        "middle",
        "range",
        "bridge",
        "stars",
        "aurora",
        "wish",
        "snow0",
        "snow1",
        "snow2",
    ]
}


def draw(
    tex, x=0, y=0, w=None, h=None, alpha=1, color=(1, 1, 1), offset=(0, 0, 1, 1), mode=0
):
    if alpha <= 0 or x >= 1600 or y >= 900:
        return
    if isinstance(tex, str):
        tex = assets[tex]
    w = w or tex.width
    h = h or tex.height
    if x + w <= 0 or y + h <= 0:
        return
    program["rect"].value = (x, y, w, h)
    program["tint"].value = (*color, alpha)
    program["offset"].value = offset
    program["mode"].value = mode
    tex.use(0)
    vao.render(gl.TRIANGLE_STRIP, vertices=4)


def col(c):
    return np.array(list(bytes.fromhex(c))) / 255.0


pal = [
    [col(c) for c in r.split()]
    for r in [
        "020a20 102e60 4886ad 4278e9 55f2d8",
        "20091e 861032 dc6447 f52638 ffbb67",
        "10052b 430d64 e73975 cf15ac 4cfed5",
    ]
]


def bez(t):
    t = max(0, min(1, t))
    x = t
    for k in range(5):
        x -= (1.26 * x - 0.78 * x * x + 0.52 * x**3 - t) / (
            1.26 - 1.56 * x + 1.56 * x * x
        )
    return x * x * (3 - 2 * x)


def sky(t, num, f):
    a, b, c, d, e = [p * (1 - f) + q * f for p, q in zip(pal[num], pal[(num + 1) % 3])]
    for k, v in zip("abc", [a, b, c]):
        program[k].value = tuple(v)
    draw("stars", mode=1)
    for j in range(2):
        draw(
            "aurora",
            -90 + 58 * sin(t * pi / 15 + j),
            -19 + 15 * sin(2 * pi * t / 22.5 + j * 3),
            1780,
            900,
            0.62,
            tuple(e / np.array([0.333, 0.95, 0.85])),
        )
    draw("stars")

    return d


assets["black"] = texture(Image.new("RGBA", (1, 1), (0, 0, 0, 68)))
puff = Image.new("RGBA", (96, 96))
dd = ImageDraw.Draw(puff)
for j in reversed(range(1, 49)):
    dd.ellipse(
        (48 - j, 48 - j, 48 + j, 48 + j), fill=(255, 238, 222, int(109 * (1 - j / 48)))
    )
assets["smoke"] = texture(puff)
fx = Path("animation/lanterns.svg").read_text()
lanterns = [
    list(map(float, x))
    for x in re.findall(
        r'<g transform="translate\((\d+) (\d+)\) scale\(([.0-9]+)\)"><g><animateTransform[^>]+begin="-([.0-9]+)s" dur="(\d+)s"',
        fx,
    )
]
print("lanterns", len(lanterns), ctx.info["GL_RENDERER"], flush=True)


@lru_cache(None)
def actor(k, i):
    if k == "wave":
        im = Image.open("film/soft%02d.png" % i).convert("RGBA")
        return texture(
            radiance(Image.blend(im, bloom(im), 0.12), 0.41).crop((120, 115, 300, 322))
        )
    if k == "ride":
        im = (
            read("ride%02d" % (i // 5))
            if i % 5 == 0
            else Image.open("film/r%03d.png" % i).convert("RGBA")
        )
        # A nonrotating central hub keeps the five-point star upright as the repeating spokes rotate.
        if i:
            mask = Image.new("L", im.size)
            ImageDraw.Draw(mask).ellipse((254, 254, 326, 326), 255)
            im.paste(read("ride00"), (0, 0), mask.filter(ImageFilter.GaussianBlur(1)))
        return texture(im)
    return texture(dict(train=trainat, walk=stag, sky=ride, light=lights)[k](i))


def tween(k, u, n, x, y):
    i = int(u)
    v = u - i
    tex = actor(k, i % n)
    if x >= 1600 or x + tex.width <= 0:
        return
    actor(k, (i + 1) % n).use(1)
    program["frac"].value = v
    draw(tex, x, y, mode=3)


poses = json.load(open("film/gentle.json"))
windProgram = ctx.program(
    vertex_shader="""#version 330
uniform vec3 center;
uniform vec2 angles;
uniform vec3 controls[3];
uniform bool cord;
out vec3 normal;
out vec3 position;
const float pi=3.14159265;
void main(){
 int k=gl_VertexID%6;
 float u=(k==1||k==2||k==4)?1.:0.,v=(k==2||k>=4)?1.:0.;
 if(cord){
 float t=(float(gl_VertexID/6)+u)/20.;
 vec3 p=mix(mix(controls[0],controls[1],t),mix(controls[1],controls[2],t),t);
 p.z-=.46*(1.-t)*(1.-t);p.x+=(v-.5)*.032;position=p;normal=vec3(0,-1,0);
 }else{
 float a=2*pi*(float(gl_VertexID/6%32)+u)/32.,b=pi*(float(gl_VertexID/192)+v)/24.;
 vec3 unit=vec3(cos(a)*sin(b),sin(a)*sin(b),cos(b));
 float w=.397+.05*unit.z;
 vec3 r=vec3(w,w,.531);
 vec2 c=cos(angles),s=sin(angles);
 mat3 rot=mat3(c.y,0,-s.y,s.x*s.y,c.x,s.x*c.y,c.x*s.y,-s.x,c.x*c.y);
 normal=normalize(rot*(unit/r-vec3(0,0,.18)));
 position=center+rot*(unit*r);
 }
 vec3 p=position;
 gl_Position=vec4((p.x*50)/360.,(140.-50.*(.9781476*p.z+.20791169*p.y))/172.,(p.y*.9781476-p.z*.20791169)/15.,1.);
}""",
    fragment_shader="""#version 330
uniform vec3 paint;
uniform bool cord;
in vec3 normal;
in vec3 position;
out vec4 outColor;
void main(){
 if(cord){outColor=vec4(.8,.66,.42,1.);return;}
 vec3 n=normalize(normal),v=vec3(0,-.978,.208);
 vec3 l=normalize(vec3(-.55,-.77,1.));
 float rim=pow(1.-clamp(dot(n,v),0.,1.),2.);
 vec3 c=paint*(.37+.53*max(dot(l,n),0.)+.2*max(n.z,0.))+.13*paint*rim;
 c+=vec3(.69,.78,1.)*pow(max(dot(n,normalize(v+l)),0.),76.);
 c+=vec3(.98,.34,.11)*pow(max(dot(n,normalize(vec3(.8,-.25,.55))),0.),14.)*.61;
 c+=vec3(.11,.69,1.)*pow(max(dot(n,normalize(vec3(-.81,-.19,-.56))),0.),16.)*.69;
 c+=vec3(.96,.24,.47)*rim*.16;
 outColor=vec4(c,1.);
}""",
)
windVao = ctx.vertex_array(windProgram, [])
bfb = ctx.simple_framebuffer((1440, 688), components=4)
texwind = ctx.texture((1440, 688), 4)
dst = ctx.framebuffer([texwind])


def gust(frame, p):
    if p < 1.17 or p > 2.91:
        return
    bfb.use()
    bfb.clear(0, 0, 0, 0, depth=1)
    ctx.enable(gl.DEPTH_TEST)
    for j, (pt, rot, points) in enumerate(poses[frame % 600]):
        windProgram["paint"].value = tuple(
            col(["be0b4d", "088cb4", "eaa33a", "cd1231", "1ac895", "8e279e"][j % 6])
        )
        windProgram["center"].value = pt
        windProgram["angles"].value = rot[:2]
        windProgram["controls"].value = points
        windProgram["cord"].value = True
        windVao.render(gl.TRIANGLES, vertices=120)
        windProgram["cord"].value = False
        windVao.render(gl.TRIANGLES, vertices=4608)
    ctx.disable(gl.DEPTH_TEST)
    ctx.copy_framebuffer(dst, bfb)
    fb.use()
    for j, x in enumerate([4035, 5205]):
        draw(texwind, x - 2000 * p, 473.6, 360, 344, offset=(0.5 * j, 0, 0.5, 1))


def scene(frame):
    t = frame / 60.0
    num = stop
    f = bez((t - 85) / 5) if depart else 0
    p = num + f
    d = sky(t, num, f)
    draw("black", 0, 0, 1600, 900)
    sx = -0.6 + (t % 30) / 30 * 2.15
    if -0.38 < sx < 1.01:
        tween("sky", 24 * t, 24, 1600 * sx, 70 + 6 * sin(2 * pi * t / 5))
    draw("range", -1600 * p * (2 / 3))
    draw("bridge")
    if t % 18 < 12:
        tween("train", 24 * t, 40, -576 + (t % 18) * 180, 382)
    draw("middle", -1600 * p)
    wx = 4155 - 1600 * p
    if -580 < wx < 1600:
        draw(actor("ride", frame % 200), wx, 134)
    for x, y in [(219, 538), (482, 561), (1166, 562), (1432, 538)]:
        x = (x - 1600 * p + 120) % 4800 - 120
        if x > 1624:
            continue
        for j in range(6):
            q = ((t + j) % 6) / 6
            s = 12 + 60 * q
            draw(
                "smoke",
                x + 81 * q * q - s / 2,
                y - 104 * q - s / 2,
                s,
                s,
                0.44 * sin(pi * q),
            )
    for x, y, k, delay, dur in lanterns:
        x = (x - 1600 * p + 330) % 4800 - 330
        if x > 1700:
            continue
        dur = 90 / round(90 / dur)
        q = (t + delay) % dur / dur
        dx = np.interp(q, [0, 1 / 3, 2 / 3, 1], [0, 48, 16, 116])
        dy = np.interp(q, [0, 1 / 3, 2 / 3, 1], [0, -250, -570, -1200])
        draw(
            "wish",
            x + k * (dx - 80),
            y + k * (dy - 80),
            160 * k,
            160 * k,
            min(1, 4 * q, 4 * (1 - q)),
        )
    # Strings anchored behind the presents. The wind field repeats every ten seconds.
    gust(frame, p)
    draw("front", 0, 0, 1600, 900, offset=(p / 3, 0, 1600 / 6000, 1))
    x = 2080 - 2000 * p
    if -180 < x < 1600:
        cycle = (frame - 594) % 360
        draw(
            actor("wave", min(cycle % 70, 70 - cycle % 70) if cycle < 210 else 0),
            x,
            531,
        )
    nx = (0.054 * (t % 30) - 0.22 - (p - num) * 1.25 + 0.4) % 3.75 - 0.4
    if -0.2 < nx < 1:
        tween("walk", 24 * t, 30, nx * 1600, 648)
    draw(
        "stars",
        mode=2,
        color=tuple(d),
        alpha=[0.161, 0.267, 0.145][num] * (1 - f)
        + [0.161, 0.267, 0.145][(num + 1) % 3] * f,
    )
    for j, (dur, drift) in enumerate([(18, 51), (15, -97), (11.25, 115)]):
        tex = assets["snow" + str(j)]
        q = t / dur
        draw(
            tex,
            0,
            0,
            1600,
            900,
            offset=(
                -drift * (1 - cos(q * 2 * pi)) * 0.5 / tex.width,
                -q,
                1600 / tex.width,
                900 / tex.height,
            ),
        )
    tween("light", 12 * t, 120, 0, 2)
    return fb.read(components=4, alignment=4)


stop = int(sys.argv[1])
depart = False
if stop not in (0, 1, 2):
    raise ValueError("Choose station 0, 1 or 2")
if "test" in sys.argv:
    for t in [9, 10, 11, 13, 14, 20, 21, 22, 23, 24]:
        im = Image.frombytes("RGBA", (W, H), scene(t * 60))
        im.resize((960, 540)).save("film/sample%d.png" % t)
else:
    cmd = [
        "ffmpeg",
        "-hide_banner",
        "-loglevel",
        "warning",
        "-y",
        "-f",
        "rawvideo",
        "-pix_fmt",
        "rgba",
        "-s",
        "1920x1080",
        "-r",
        "60",
        "-i",
        "-",
        "-an",
        "-c:v",
        "h264_nvenc",
        "-preset",
        "p5",
        "-tune",
        "hq",
        "-rc",
        "vbr",
        "-cq",
        "24",
        "-b:v",
        "0",
        "-maxrate",
        "12M",
        "-bufsize",
        "24M",
        "-pix_fmt",
        "yuv420p",
        "-g",
        "60",
        "-bf",
        "0",
        "-force_key_frames",
        "expr:gte(t,n_forced*1)",
        "-movflags",
        "+frag_keyframe+empty_moov+default_base_moof",
        "film/slow%d.mp4" % stop,
    ]
    pr = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    try:
        for i in range(5700):
            depart = i >= 5400
            pr.stdin.write(scene(i - 300 if depart else i))
            if i % 300 == 0:
                print(i, round(time.time() - start, 1), flush=True)
    finally:
        pr.stdin.close()
        exitcode = pr.wait()
    if exitcode:
        raise subprocess.CalledProcessError(exitcode, cmd)
