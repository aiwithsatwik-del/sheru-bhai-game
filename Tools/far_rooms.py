"""Light copies of the rooms, for when the player looks into a house from far away. Used by to_unity.py.

A room is hundreds of loose pieces: sofas, cups, floor tiles. Pieces with many triangles are simplified, and then those
that show the least for their triangles are left out, such as cups, screws and books. Both UV sets stay, so the baked light still fits.
"""
import bpy
import numpy as np


def pieces(mesh):
    """For every triangle the number of its piece and its area, and for every piece its size."""
    n = len(mesh.vertices)
    co, tri = np.empty(n * 3), np.empty(len(mesh.polygons) * 3, int)
    mesh.vertices.foreach_get("co", co)
    mesh.loops.foreach_get("vertex_index", tri)
    co, tri = co.reshape(-1, 3), tri.reshape(-1, 3)
    _, same = np.unique(np.round(co, 4), axis=0, return_inverse=True)
    t = same.reshape(-1)[tri]
    label = np.arange(t.max() + 1)
    while True:                                                 # the lowest number spreads through each piece
        low = label[t].min(1)
        new = label.copy()
        for k in range(3):
            np.minimum.at(new, t[:, k], low)
        new = new[new]
        if (new == label).all():
            break
        label = new
    a, b, c = co[tri[:, 0]], co[tri[:, 1]], co[tri[:, 2]]
    which = np.unique(label[t[:, 0]], return_inverse=True)[1].reshape(-1)
    low, high = np.full((which.max() + 1, 3), 1e9), np.full((which.max() + 1, 3), -1e9)
    for p in (a, b, c):
        np.minimum.at(low, which, p), np.maximum.at(high, which, p)
    return which, np.linalg.norm(np.cross(b - a, c - a), axis=1) / 2, high - low


def keep_only(o, faces):
    """Deletes every face that is not marked."""
    o.data.polygons.foreach_set("select", ~faces)
    bpy.ops.object.select_all(action="DESELECT")
    bpy.context.view_layer.objects.active = o
    o.select_set(True)
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_mode(type="FACE")
    bpy.ops.object.mode_set(mode="OBJECT")
    o.data.polygons.foreach_set("select", ~faces)
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.delete(type="FACE")
    bpy.ops.object.mode_set(mode="OBJECT")


def copy(o, name):
    c = o.copy()
    c.data = o.data.copy()
    c.name = c.data.name = name
    bpy.context.collection.objects.link(c)
    return c


def simpler(room, name, many, ratio):
    """A copy whose marked pieces have only this share of their triangles."""
    heavy, rest = copy(room, name + "_a"), copy(room, name)
    if not many.any():
        bpy.data.objects.remove(heavy)
        return rest
    keep_only(heavy, many), keep_only(rest, ~many)
    bpy.ops.object.select_all(action="DESELECT")
    bpy.context.view_layer.objects.active = heavy
    heavy.select_set(True)
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.mesh.remove_doubles(threshold=.0005)                 # or every flat face falls off when it is simplified
    bpy.ops.object.mode_set(mode="OBJECT")
    m = heavy.modifiers.new("fewer", "DECIMATE")
    m.ratio = ratio
    bpy.ops.object.modifier_apply(modifier=m.name)
    rest.select_set(True)
    bpy.context.view_layer.objects.active = rest
    bpy.ops.object.join()
    return rest


def far_room(room, name, share=.33, ratio=.2):
    """A copy of a room with at most this share of its triangles."""
    most = len(room.data.polygons) * share
    which, area, _ = pieces(room.data)
    count = np.bincount(which)
    many = ((count >= 24) & (np.bincount(which, area) / count < .004))[which]      # not walls and patterned floors: their colours would run together
    far = simpler(room, name, many, ratio)
    which, area, size = pieces(far.data)
    count = np.bincount(which)
    show = np.bincount(which, area) / count * np.clip(size.max(1), .05, .5)       # how much it shows for its triangles
    sign = (size[:, :2].min(1) < .06) & (size[:, 2] > .15) & (size[:, 2] < 1.2)
    show[sign] *= 5                                              # letters and signs on walls: everybody sees one that is missing
    order = np.argsort(-show)
    stay = np.zeros(len(count), bool)
    stay[order[np.cumsum(count[order]) <= most]] = True
    keep_only(far, stay[which])
    far.name = far.data.name = name
    return far
