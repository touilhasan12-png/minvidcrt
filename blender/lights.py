"""Minecraft-like sun + ambient fill."""
import bpy, math

def add_lights(scene: bpy.types.Scene):
    sun = bpy.data.lights.new("Sun", "SUN"); sun.energy = 2.8; sun.angle = math.radians(2.5)
    sun.color = (1.0, 0.98, 0.92)
    sun_obj = bpy.data.objects.new("Sun", sun); scene.collection.objects.link(sun_obj)
    sun_obj.rotation_euler = (math.radians(50), 0, math.radians(-30))
    fill = bpy.data.lights.new("Fill", "SUN"); fill.energy = 0.5; fill.color = (0.75, 0.80, 1.0)
    fill_obj = bpy.data.objects.new("Fill", fill); scene.collection.objects.link(fill_obj)
    fill_obj.rotation_euler = (math.radians(130), 0, math.radians(150))
