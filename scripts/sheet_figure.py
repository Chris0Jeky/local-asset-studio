"""Build one textured standing figure (GLB) from a front, side and back character sheet.

Runs on the processor with numpy, scipy and scikit-image; no model files, no graphics card, no network. The front view
gives the outline, the side view gives the depth of every row, and each row is rounded between the two. The three views
are then projected back as the texture. It is a simple figure to look at, scale and place: arms and legs are plain
tubes, nothing is rigged, and the character's right side repeats the drawn left side.

    python scripts/sheet_figure.py sheet.png figure.glb [--height 1.8]
"""
import argparse
import io
import json
import struct
import sys

import numpy as np
from PIL import Image
from scipy import ndimage as nd
from skimage import measure

ROWS = 220            # rows in the solid; the texture keeps TEXTURE rows
TEXTURE = 1000
ROUND = 2.4           # 2 is an ellipse, larger is boxier
MAX_PIXELS = 40_000_000


class SheetError(ValueError):
    """The picture is not a sheet this can read. The message is shown to the person."""


def figure_mask(pixels):
    """The figure without the plain ground or its cast shadow."""
    pixels = pixels.astype(int)
    edge = np.concatenate([pixels[:6].reshape(-1, 3), pixels[-6:].reshape(-1, 3), pixels[:, :6].reshape(-1, 3), pixels[:, -6:].reshape(-1, 3)])
    ground = np.median(edge, 0)
    if np.mean(np.abs(edge - ground).max(1) < 24) < .6: raise SheetError('The ground behind the figures is not plain enough to cut them out')
    high, low = pixels.max(2), pixels.min(2)
    shadow = (high - low < 30) & (low > 138) & (pixels[..., 2] >= pixels[..., 0] - 4)   # light and colourless
    mask = (np.abs(pixels - ground).max(2) > 28) & ~shadow
    mask = nd.binary_closing(nd.binary_opening(mask), iterations=3)
    # Pale skin or white cloth can look like the ground. A hole is a real gap (between an arm and the body) only when it
    # is large and shows the ground itself.
    holes, count = nd.label(nd.binary_fill_holes(mask) & ~mask)
    if count:
        size = nd.sum(holes > 0, holes, range(1, count + 1)); away = np.abs(pixels - ground).max(2)
        for index, area in enumerate(size, 1):
            if area < mask.sum() * .004 or np.median(away[holes == index]) > 7: mask |= holes == index
    return mask


def views(image):
    """The front, side and back figures, left to right, as (pixels, mask) cut to their own box."""
    if image.width * image.height > MAX_PIXELS: raise SheetError('The sheet must be at most 40 megapixels')
    pixels = np.asarray(image.convert('RGB')); mask = figure_mask(pixels)
    parts, count = nd.label(nd.binary_dilation(mask, iterations=2)); found = []
    for index, box in enumerate(nd.find_objects(parts), 1):
        if box[0].stop - box[0].start > image.height * .55: found.append((box[1].start, index, box))
    if len(found) != 3:
        raise SheetError(f'This needs three separate standing figures side by side: front, side and back. It found {len(found)}')
    if any(box[1].stop - box[1].start > box[0].stop - box[0].start for _, _, box in found): raise SheetError('A figure here is wider than it is tall, so it is not standing')
    return [(pixels[box], mask[box] & (parts[box] == index)) for _, index, box in sorted(found, key=lambda item: item[0])]


def fit(view, height):
    pixels, mask = view; size = (max(8, round(pixels.shape[1] * height / pixels.shape[0])), height)
    return np.asarray(Image.fromarray(pixels).resize(size, 1)), np.asarray(Image.fromarray((mask * 255).astype('uint8')).resize(size, 1)) > 127


def runs(row):
    steps = np.diff(np.r_[0, row.astype(int), 0])
    return [(a, b) for a, b in zip(np.where(steps == 1)[0], np.where(steps == -1)[0]) if b - a >= 2]


def solid(front, side):
    """Vertices (row, x, z) and triangles of the rounded body between the two outlines."""
    height, width = front.shape; depth = side.shape[1]; near, far = np.full(height, np.nan), np.full(height, np.nan)
    for y in range(height):
        spans = runs(side[y])
        if spans: near[y], far[y] = spans[0][0], spans[-1][1]
    known = np.where(~np.isnan(near))[0]; rows = np.arange(height)
    near, far = [nd.gaussian_filter1d(nd.median_filter(np.interp(rows, known, line[known]), max(3, height // 25)), height / 110) for line in (near, far)]
    pad = 4; field = np.full((height + 2 * pad, width + 2 * pad, depth + 2 * pad), -1., 'float32')
    across, along = np.arange(width) + .5, np.arange(depth) + .5
    for y in range(height):
        spans = runs(front[y]); middle, half_depth = (near[y] + far[y]) / 2, max(1.5, (far[y] - near[y]) / 2)
        for a, b in spans:
            half = (b - a) / 2; reach = half_depth
            if len(spans) >= 3 and not a <= width / 2 <= b: reach = min(half_depth, half * 1.25)   # an arm beside the body
            value = 1 - (np.abs((across - (a + b) / 2) / half)[:, None] ** ROUND + np.abs((along - middle) / reach)[None] ** ROUND)
            cell = field[y + pad, pad:-pad, pad:-pad]; np.maximum(cell, value, out=cell)
    vertices, triangles, _, _ = measure.marching_cubes(nd.gaussian_filter(field, (1.3, 1., 1.)), 0.)
    return vertices - pad, triangles


def bleed(pixels, mask):
    """Carry the figure's own colours past its edge, so no ground colour shows on the surface."""
    inner = nd.binary_erosion(mask, iterations=2); index = nd.distance_transform_edt(~inner, return_distances=False, return_indices=True)
    return pixels[index[0], index[1]]


def textured(image, metres):
    found = views(image); small = [fit(view, ROWS)[1] for view in found]; cells, triangles = solid(small[0], small[1])
    large = [bleed(*fit(view, TEXTURE)) for view in found]; edges = np.r_[0, np.cumsum([view.shape[1] for view in large])]; atlas = np.concatenate(large, 1)
    width, depth = small[0].shape[1], small[1].shape[1]; row, x, z = cells.T
    # y up, facing +z: the side view looks to the left, so its left edge is the front
    points = np.stack([(x - width / 2), ROWS - row, depth / 2 - z], 1) * metres / ROWS
    corner = points[triangles]; normal = np.cross(corner[:, 1] - corner[:, 0], corner[:, 2] - corner[:, 0])
    if (normal * (corner[:, 0] - points.mean(0))).sum() < 0: triangles, normal = triangles[:, ::-1], -normal
    smooth = np.zeros_like(points)
    for column in range(3): np.add.at(smooth, triangles[:, column], normal)
    smooth /= np.linalg.norm(smooth, axis=1, keepdims=True) + 1e-12
    facing = smooth[triangles].mean(1); view = np.where(np.abs(facing[:, 0]) > np.abs(facing[:, 2]) * 3.2, 1, np.where(facing[:, 2] > 0, 0, 2))
    flat = triangles.reshape(-1); view = np.repeat(view, 3)
    place = np.select([view == 0, view == 1], [x[flat] / width, z[flat] / depth], 1 - x[flat] / width).clip(0, 1)
    u = (edges[view] + place * np.diff(edges)[view]) / atlas.shape[1]; v = (row[flat] / ROWS).clip(0, 1)
    _, first, order = np.unique(flat.astype(np.int64) * 3 + view, return_index=True, return_inverse=True)
    return points[flat][first], smooth[flat][first], np.stack([u, v], 1)[first], order.reshape(-1), atlas


def glb(points, normals, uv, index, atlas):
    picture = io.BytesIO(); Image.fromarray(atlas).save(picture, 'PNG'); points = points.astype('<f4')
    blocks = [points.tobytes(), normals.astype('<f4').tobytes(), uv.astype('<f4').tobytes(), index.astype('<u4').tobytes(), picture.getvalue()]
    data, spans = b'', []
    for position, block in enumerate(blocks):
        data += b'\0' * (-len(data) % 4); span = {'buffer': 0, 'byteOffset': len(data), 'byteLength': len(block)}
        if position < 4: span['target'] = 34963 if position == 3 else 34962
        spans.append(span); data += block
    data += b'\0' * (-len(data) % 4); vector = {'componentType': 5126, 'count': len(points)}
    document = {
        'asset': {'version': '2.0', 'generator': 'Local Asset Studio sheet figure'}, 'scene': 0, 'scenes': [{'nodes': [0]}],
        'nodes': [{'mesh': 0, 'name': 'Figure'}],
        'meshes': [{'name': 'Figure', 'primitives': [{'attributes': {'POSITION': 0, 'NORMAL': 1, 'TEXCOORD_0': 2}, 'indices': 3, 'material': 0}]}],
        'materials': [{'name': 'Sheet', 'pbrMetallicRoughness': {'baseColorTexture': {'index': 0}, 'metallicFactor': 0, 'roughnessFactor': .9}}],
        'textures': [{'source': 0, 'sampler': 0}], 'samplers': [{'magFilter': 9729, 'minFilter': 9987, 'wrapS': 33071, 'wrapT': 33071}],
        'images': [{'bufferView': 4, 'mimeType': 'image/png'}],
        'accessors': [{'bufferView': 0, 'type': 'VEC3', 'min': points.min(0).tolist(), 'max': points.max(0).tolist(), **vector}, {'bufferView': 1, 'type': 'VEC3', **vector},
                      {'bufferView': 2, 'type': 'VEC2', **vector}, {'bufferView': 3, 'type': 'SCALAR', 'componentType': 5125, 'count': len(index)}],
        'bufferViews': spans, 'buffers': [{'byteLength': len(data)}]}
    head = json.dumps(document, separators=(',', ':')).encode(); head += b' ' * (-len(head) % 4)
    return struct.pack('<III', 0x46546C67, 2, 28 + len(head) + len(data)) + struct.pack('<II', len(head), 0x4E4F534A) + head + struct.pack('<II', len(data), 0x004E4942) + data


def build(source, target, metres=1.8):
    with Image.open(source) as image: result = textured(image, metres)
    raw = glb(*result)
    with open(target, 'xb') as stream: stream.write(raw)
    return {'vertices': len(result[0]), 'triangles': len(result[3]) // 3, 'bytes': len(raw), 'height_m': metres}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0]); parser.add_argument('sheet'); parser.add_argument('figure'); parser.add_argument('--height', type=float, default=1.8)
    args = parser.parse_args(argv)
    if not .01 <= args.height <= 100: parser.error('height must be 0.01 to 100 metres')
    try: print(json.dumps(build(args.sheet, args.figure, args.height)))
    except SheetError as error: print(json.dumps({'error': str(error)})); return 3
    return 0


if __name__ == '__main__': sys.exit(main())
