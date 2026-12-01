"""Environments: terrain and scattering (rocks, trees, props) with Geometry Nodes.

    from environment import terrain, scatter, instance_count
    ground = terrain("Ground", size=40, height=2.5, noise_scale=0.6)
    scatter(ground, rock, density=0.4, seed=3, scale=(0.5, 1.4))

All node and socket names verified in bpy 5.3 (DistributePointsOnFaces, InstanceOnPoints,
ObjectInfo, RandomValue; node_group.interface for the group sockets).
"""
import math

import bpy

from blendlib import add_mod, hide_helper, smooth


def terrain(name, size=40.0, height=2.0, noise_scale=0.5, subdiv=64, seed=0):
    """A ground plane with rolling hills: grid + Displace by a Clouds texture."""
    bpy.ops.mesh.primitive_grid_add(x_subdivisions=subdiv, y_subdivisions=subdiv, size=size)
    g = bpy.context.object
    g.name = name
    tex = bpy.data.textures.new(name + "_Noise", 'CLOUDS')
    tex.noise_scale = noise_scale * size / 4
    tex.noise_depth = 3
    d = add_mod(g, 'DISPLACE', 'Hills', texture=tex, strength=height, mid_level=0.5)
    d.texture_coords = 'GLOBAL'
    smooth(g)
    return g


def scatter(surface, instance_obj, density=0.5, seed=0, scale=(0.7, 1.3), random_yaw=True,
            name="Scatter", clear=()):
    """Instance instance_obj over surface (points per square metre = density).

    Adds a Geometry Nodes modifier: Distribute Points on Faces -> Instance on Points
    (random scale in `scale`, random rotation about Z) -> joined with the surface.
    clear: [(x, y, radius), ...] zones kept free (points there are deleted), e.g. where the
    subject stands: a rock grew through a creature placed after the scatter.
    The source object is hidden (hide_helper); instances render. Returns the modifier.
    """
    ng = bpy.data.node_groups.new(name, 'GeometryNodeTree')
    ng.interface.new_socket(name="Geometry", in_out='INPUT', socket_type='NodeSocketGeometry')
    ng.interface.new_socket(name="Geometry", in_out='OUTPUT', socket_type='NodeSocketGeometry')
    n = ng.nodes
    gin, gout = n.new('NodeGroupInput'), n.new('NodeGroupOutput')
    dist = n.new('GeometryNodeDistributePointsOnFaces')
    dist.inputs["Density"].default_value = density
    dist.inputs["Seed"].default_value = seed
    info = n.new('GeometryNodeObjectInfo')
    info.inputs["Object"].default_value = instance_obj
    inst = n.new('GeometryNodeInstanceOnPoints')
    rs = n.new('FunctionNodeRandomValue')
    rs.data_type = 'FLOAT'
    rs.inputs["Min"].default_value = scale[0]
    rs.inputs["Max"].default_value = scale[1]
    rs.inputs["Seed"].default_value = seed + 1
    join = n.new('GeometryNodeJoinGeometry')
    L = ng.links.new
    L(gin.outputs["Geometry"], dist.inputs["Mesh"])
    points = dist.outputs["Points"]
    for (cx, cy, cr) in clear:                     # delete points inside each clear zone
        pos = n.new('GeometryNodeInputPosition')
        sep = n.new('ShaderNodeSeparateXYZ')
        comb = n.new('ShaderNodeCombineXYZ')
        L(pos.outputs["Position"], sep.inputs["Vector"])
        L(sep.outputs["X"], comb.inputs["X"])
        L(sep.outputs["Y"], comb.inputs["Y"])      # Z left 0: distance measured in plan
        dist2 = n.new('ShaderNodeVectorMath')
        dist2.operation = 'DISTANCE'
        dist2.inputs[1].default_value = (cx, cy, 0)
        L(comb.outputs["Vector"], dist2.inputs[0])
        cmp = n.new('FunctionNodeCompare')
        cmp.data_type = 'FLOAT'
        cmp.operation = 'LESS_THAN'
        cmp.inputs[1].default_value = cr
        L(dist2.outputs["Value"], cmp.inputs[0])
        dele = n.new('GeometryNodeDeleteGeometry')
        dele.domain = 'POINT'
        L(points, dele.inputs["Geometry"])
        L(cmp.outputs["Result"], dele.inputs["Selection"])
        points = dele.outputs["Geometry"]
    L(points, inst.inputs["Points"])
    L(info.outputs["Geometry"], inst.inputs["Instance"])
    L(rs.outputs["Value"], inst.inputs["Scale"])
    if random_yaw:
        rr = n.new('FunctionNodeRandomValue')
        rr.data_type = 'FLOAT_VECTOR'
        rr.inputs["Max"].default_value = (0, 0, 2 * math.pi)   # Min stays (0, 0, 0)
        rr.inputs["Seed"].default_value = seed + 2
        L(rr.outputs["Value"], inst.inputs["Rotation"])
    L(gin.outputs["Geometry"], join.inputs["Geometry"])
    L(inst.outputs["Instances"], join.inputs["Geometry"])
    L(join.outputs["Geometry"], gout.inputs["Geometry"])
    mod = surface.modifiers.new(name, 'NODES')
    mod.node_group = ng
    hide_helper(instance_obj)
    return mod


def instance_count(obj):
    """How many instances obj's modifiers create (for measuring a scatter)."""
    deps = bpy.context.evaluated_depsgraph_get()
    return sum(1 for i in deps.object_instances if i.is_instance and i.parent
               and i.parent.original == obj)
