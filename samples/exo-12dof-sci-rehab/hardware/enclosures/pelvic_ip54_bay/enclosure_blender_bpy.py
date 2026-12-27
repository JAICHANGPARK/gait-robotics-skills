# Safe Blender Lab MCP / bpy preview script (non-destructive to active scene add-ons)
import bpy

outer_l = 0.147000
outer_w = 0.112000
total_z = 0.033500

bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.0, 0.0, total_z / 2.0))
shell = bpy.context.active_object
shell.name = "PCB_Enclosure_Box"
shell.scale = (outer_l, outer_w, total_z)
bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
