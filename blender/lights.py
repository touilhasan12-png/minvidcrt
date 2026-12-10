"""Warm morning sun + cool sky fill, strong enough for crisp blocky shadows."""
import bpy, math


def add_lights(scene):
    sun = bpy.data.lights.new('Sun', 'SUN'); sun.energy = 3.6; sun.angle = math.radians(1.5); sun.color = (1.0, .93, .80)
    so = bpy.data.objects.new('Sun', sun); scene.collection.objects.link(so)
    so.rotation_euler = (math.radians(52), 0, math.radians(-35))
    fill = bpy.data.lights.new('Fill', 'SUN'); fill.energy = .7; fill.color = (.70, .80, 1.0)
    fo = bpy.data.objects.new('Fill', fill); scene.collection.objects.link(fo)
    fo.rotation_euler = (math.radians(120), 0, math.radians(150))
