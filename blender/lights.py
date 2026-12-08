"""Lighting and sky setup per time of day and weather."""

import math

import bpy

TIME_PRESETS = {
    "dawn": {"angle": 8, "energy": 2.2, "color": (1.0, 0.72, 0.52), "sky": (0.35, 0.42, 0.65), "strength": 0.45},
    "morning": {"angle": 35, "energy": 4.0, "color": (1.0, 0.94, 0.85), "sky": (0.45, 0.6, 0.9), "strength": 0.7},
    "noon": {"angle": 70, "energy": 5.2, "color": (1.0, 0.98, 0.95), "sky": (0.5, 0.68, 1.0), "strength": 0.9},
    "sunset": {"angle": 12, "energy": 3.2, "color": (1.0, 0.56, 0.28), "sky": (0.42, 0.26, 0.32), "strength": 0.5},
    "night": {"angle": 25, "energy": 0.6, "color": (0.55, 0.65, 1.0), "sky": (0.03, 0.05, 0.12), "strength": 0.2},
}


def setup_world(time_of_day="sunset", weather="clear", max_shadow_lights=3):
    preset = TIME_PRESETS.get(time_of_day, TIME_PRESETS["sunset"])
    scene = bpy.context.scene

    world = bpy.data.worlds.get("VoxelWorld") or bpy.data.worlds.new("VoxelWorld")
    scene.world = world
    world.use_nodes = True
    nodes = world.node_tree.nodes
    links = world.node_tree.links
    nodes.clear()
    out = nodes.new("ShaderNodeOutputWorld")
    bg = nodes.new("ShaderNodeBackground")
    sky = nodes.new("ShaderNodeTexSky")
    try:
        sky.sky_type = "NISHITA"
        sky.sun_elevation = math.radians(preset["angle"])
        sky.sun_rotation = math.radians(135)
        sky.altitude = 200
        sky.air_density = 1.4 if weather == "fog" else 1.0
        sky.dust_density = 2.5 if weather in ("fog", "rain") else 1.0
        links.new(sky.outputs[0], bg.inputs["Color"])
    except Exception:
        bg.inputs["Color"].default_value = (*preset["sky"], 1.0)
    bg.inputs["Strength"].default_value = preset["strength"]
    links.new(bg.outputs[0], out.inputs["Surface"])

    sun_data = bpy.data.lights.new("KeySun", type="SUN")
    sun_data.energy = preset["energy"]
    sun_data.color = preset["color"]
    sun_data.angle = math.radians(2.5)
    sun = bpy.data.objects.new("KeySun", sun_data)
    sun.rotation_euler = (math.radians(90 - preset["angle"]), 0, math.radians(135))
    scene.collection.objects.link(sun)

    lights = [sun]
    if max_shadow_lights >= 2:
        fill_data = bpy.data.lights.new("Fill", type="AREA")
        fill_data.energy = 220 if time_of_day != "night" else 90
        fill_data.size = 12
        fill_data.color = (0.7, 0.8, 1.0)
        fill = bpy.data.objects.new("Fill", fill_data)
        fill.location = (-9, -9, 9)
        fill.rotation_euler = (math.radians(55), 0, math.radians(-45))
        scene.collection.objects.link(fill)
        lights.append(fill)
    if max_shadow_lights >= 3:
        rim_data = bpy.data.lights.new("Rim", type="AREA")
        rim_data.energy = 300
        rim_data.size = 8
        rim_data.color = (1.0, 0.85, 0.7)
        rim = bpy.data.objects.new("Rim", rim_data)
        rim.location = (8, 8, 7)
        rim.rotation_euler = (math.radians(60), 0, math.radians(150))
        scene.collection.objects.link(rim)
        lights.append(rim)

    if weather == "fog":
        add_volumetric_fog(density=0.012)
    elif time_of_day == "night":
        add_volumetric_fog(density=0.004)
    return lights


def add_volumetric_fog(density=0.008):
    bpy.ops.mesh.primitive_cube_add(size=90, location=(0, 0, 18))
    cube = bpy.context.active_object
    cube.name = "FogVolume"
    mat = bpy.data.materials.new("FogMaterial")
    mat.use_nodes = True
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links
    nodes.clear()
    out = nodes.new("ShaderNodeOutputMaterial")
    vol = nodes.new("ShaderNodeVolumePrincipled")
    vol.inputs["Density"].default_value = density
    vol.inputs["Anisotropy"].default_value = 0.3
    links.new(vol.outputs[0], out.inputs["Volume"])
    cube.data.materials.append(mat)
    cube.visible_shadow = False
    return cube
