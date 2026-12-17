import bpy as b, os

s = b.context.scene
p = b.context.preferences.addons["cycles"].preferences
p.compute_device_type = "OPTIX"
p.get_devices()
for d in p.devices:
    d.use = d.type == "OPTIX"
s.render.use_persistent_data = True
s.render.image_settings.compression = 8
os.makedirs("film", exist_ok=True)
for i in range(200):
    if i % 5 == 0:
        continue
    if os.path.exists("film/r%03d.png" % i):
        continue
    t = i * 0.4
    s.frame_set(1 + int(t), subframe=t - int(t))
    s.render.filepath = os.getcwd() + "/film/r%03d.png" % i
    b.ops.render.render(write_still=True)
