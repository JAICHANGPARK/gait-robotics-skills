# Safe Blender Lab MCP / bpy preview script (non-destructive to active scene add-ons)
import bpy
import math

outer_r = 0.045000
inner_r = 0.011000
h_m = 0.023600

bpy.ops.mesh.primitive_cylinder_add(vertices=64, radius=outer_r, depth=h_m, location=(0.0, 0.0, h_m / 2.0))
shell = bpy.context.active_object
shell.name = "PCB_Enclosure_Annular"
bpy.ops.mesh.primitive_cylinder_add(vertices=64, radius=inner_r, depth=h_m * 1.4, location=(0.0, 0.0, h_m / 2.0))
bore = bpy.context.active_object
mod = shell.modifiers.new(name="HollowBore", type="BOOLEAN")
mod.operation = "DIFFERENCE"
mod.object = bore
bpy.context.view_layer.objects.active = shell
bpy.ops.object.modifier_apply(modifier=mod.name)
bpy.data.objects.remove(bore, do_unlink=True)
