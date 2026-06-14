"""
angkor/utils.py
===============
Sprite / image utility functions used across the whole game.

All public functions are safe: they catch their own exceptions,
log a warning, and return a usable fallback Surface so callers
never have to guard against None returns.
"""

import os
import math
import pygame

from angkor.exceptions import ImageLoadError
from angkor import constants as C


# ── Image loading ─────────────────────────────────────────────────────────────
def load_image_safe(
    filename:       str,
    fallback_size:  tuple = (64, 64),
    fallback_color: tuple = (120, 120, 120),
    convert_alpha:  bool  = True,
) -> pygame.Surface:
    """
    Load an image from *filename* (relative → searched in ASSET_DIR).

    Returns:
        A pygame.Surface.  On failure the surface is a solid-colour
        rectangle of *fallback_size* so callers always get a usable result.

    Raises:
        ImageLoadError internally; caught and logged here.
    """
    if not os.path.isabs(filename):
        filename = os.path.join(C.ASSET_DIR, filename)

    try:
        image = pygame.image.load(filename)
        return image.convert_alpha() if convert_alpha else image.convert()

    except (pygame.error, FileNotFoundError, OSError) as exc:
        err = ImageLoadError(filename, str(exc))
        # Only print if the file was expected to exist (basic warning):
        # print(f"[utils] {err}  — using fallback surface")
        surf = pygame.Surface(fallback_size, pygame.SRCALPHA)
        surf.fill(fallback_color + (255,))
        return surf


# ── Sprite sheet helpers ──────────────────────────────────────────────────────
def slice_spritesheet(
    sheet:       pygame.Surface,
    cols:        int,
    rows:        int,
    target_size: tuple | None = None,
) -> list[pygame.Surface]:
    """
    Split *sheet* into a flat list of frames, left-to-right then top-to-bottom.

    Args:
        sheet:       source sprite sheet.
        cols:        number of columns.
        rows:        number of rows.
        target_size: if given, each frame is smoothscaled to this size.

    Returns:
        List of pygame.Surface objects (length = cols × rows).
    """
    try:
        sw, sh = sheet.get_size()
        fw = sw // cols
        fh = sh // rows
        frames: list[pygame.Surface] = []
        for row in range(rows):
            for col in range(cols):
                rect  = pygame.Rect(col * fw, row * fh, fw, fh)
                frame = sheet.subsurface(rect).copy()
                if target_size and frame.get_size() != target_size:
                    frame = pygame.transform.smoothscale(frame, target_size)
                frames.append(frame)
        return frames
    except Exception as exc:
        print(f"[utils] slice_spritesheet error: {exc}")
        fallback = pygame.Surface(target_size or (64, 64), pygame.SRCALPHA)
        fallback.fill((120, 0, 120, 255))
        return [fallback] * (cols * rows)


def center_on_canvas(
    frame:       pygame.Surface,
    canvas_size: tuple,
) -> pygame.Surface:
    """Blit *frame* centered on a transparent canvas of *canvas_size*."""
    canvas = pygame.Surface(canvas_size, pygame.SRCALPHA)
    rect   = frame.get_rect(center=(canvas_size[0] // 2, canvas_size[1] // 2))
    canvas.blit(frame, rect.topleft)
    return canvas


def extract_sprite_from_white_cell(
    sheet:            pygame.Surface,
    rect:             pygame.Rect,
    target_size:      tuple,
    skip_top_ratio:   float = 0.18,
    padding:          int   = 8,
    largest_component:bool  = True,
    bg_threshold:     int   = 190,
) -> pygame.Surface:
    """
    Extract the largest opaque component from a white-background cell,
    make the white transparent, and rescale to *target_size*.
    """
    try:
        cell        = sheet.subsurface(rect).copy()
        scan_top    = int(cell.get_height() * skip_top_ratio)
        width, height = cell.get_size()
        visited     = set()
        best_bounds = None
        union_bounds= None
        best_size   = 0

        def _is_sprite(px: int, py: int) -> bool:
            r, g, b, a = cell.get_at((px, py))
            return a > 10 and not (r > bg_threshold
                                   and g > bg_threshold
                                   and b > bg_threshold)

        for y in range(scan_top, height):
            for x in range(width):
                if (x, y) in visited or not _is_sprite(x, y):
                    continue
                stack = [(x, y)]
                visited.add((x, y))
                bounds = [x, y, x, y]
                comp_size = 0
                while stack:
                    px, py = stack.pop()
                    comp_size += 1
                    bounds[0] = min(bounds[0], px)
                    bounds[1] = min(bounds[1], py)
                    bounds[2] = max(bounds[2], px)
                    bounds[3] = max(bounds[3], py)
                    for nx, ny in ((px+1,py),(px-1,py),(px,py+1),(px,py-1)):
                        if (0 <= nx < width and scan_top <= ny < height
                                and (nx, ny) not in visited
                                and _is_sprite(nx, ny)):
                            visited.add((nx, ny))
                            stack.append((nx, ny))
                if comp_size > best_size:
                    best_size   = comp_size
                    best_bounds = bounds
                if comp_size > 18:
                    if union_bounds is None:
                        union_bounds = bounds[:]
                    else:
                        union_bounds[0] = min(union_bounds[0], bounds[0])
                        union_bounds[1] = min(union_bounds[1], bounds[1])
                        union_bounds[2] = max(union_bounds[2], bounds[2])
                        union_bounds[3] = max(union_bounds[3], bounds[3])

        sel = best_bounds if largest_component else union_bounds
        if sel is None:
            return pygame.transform.smoothscale(cell, target_size)

        l = max(0, sel[0] - padding)
        t = max(0, sel[1] - padding)
        r = min(cell.get_width(),  sel[2] + padding + 1)
        b = min(cell.get_height(), sel[3] + padding + 1)
        sprite = cell.subsurface(pygame.Rect(l, t, r-l, b-t)).copy()

        for sy in range(sprite.get_height()):
            for sx in range(sprite.get_width()):
                cr, cg, cb, ca = sprite.get_at((sx, sy))
                if cr > bg_threshold and cg > bg_threshold and cb > bg_threshold:
                    sprite.set_at((sx, sy), (255, 255, 255, 0))

        return pygame.transform.smoothscale(sprite, target_size)

    except Exception as exc:
        print(f"[utils] extract_sprite_from_white_cell error: {exc}")
        fb = pygame.Surface(target_size, pygame.SRCALPHA)
        fb.fill((100, 0, 0, 180))
        return fb


def extract_full_sprite_cell(
    sheet:        pygame.Surface,
    rect:         pygame.Rect,
    target_size:  tuple,
    bg_threshold: int = 240,
) -> pygame.Surface:
    """
    Extract a cell without bounding-box cropping.
    Preserves aspect ratio and centres the sprite at the bottom.
    """
    try:
        cell     = sheet.subsurface(rect).copy()
        bg_color = sheet.get_at((0, 0))
        is_transparent = bg_color[3] < 255

        if is_transparent:
            min_x, min_y =  cell.get_width(),  cell.get_height()
            max_x, max_y = -1, -1
            for cy in range(cell.get_height()):
                for cx in range(cell.get_width()):
                    cr, cg, cb, ca = cell.get_at((cx, cy))
                    if ca <= 10:
                        cell.set_at((cx, cy), (cr, cg, cb, 0))
                    else:
                        min_x = min(min_x, cx); min_y = min(min_y, cy)
                        max_x = max(max_x, cx); max_y = max(max_y, cy)
            if max_x >= min_x and max_y >= min_y:
                cell = cell.subsurface(
                    pygame.Rect(min_x, min_y, max_x-min_x+1, max_y-min_y+1)
                ).copy()
        else:
            for cy in range(cell.get_height()):
                for cx in range(cell.get_width()):
                    cr, cg, cb, _ = cell.get_at((cx, cy))
                    if (abs(cr-bg_color.r) < 20
                            and abs(cg-bg_color.g) < 20
                            and abs(cb-bg_color.b) < 20):
                        cell.set_at((cx, cy), (255, 255, 255, 0))
                    elif cr > bg_threshold and cg > bg_threshold and cb > bg_threshold:
                        cell.set_at((cx, cy), (255, 255, 255, 0))
            mask  = pygame.mask.from_surface(cell)
            comps = mask.connected_components()
            if comps:
                largest = max(comps, key=lambda c: c.count())
                for cy in range(cell.get_height()):
                    for cx in range(cell.get_width()):
                        if not largest.get_at((cx, cy)):
                            cell.set_at((cx, cy), (255, 255, 255, 0))
                br = largest.get_bounding_rects()[0]
                cell = cell.subsurface(br).copy()

        cw, ch = cell.get_size()
        tw, th = target_size
        scale  = min(tw / cw, th / ch)
        nw, nh = max(1, int(cw * scale)), max(1, int(ch * scale))
        scaled = pygame.transform.smoothscale(cell, (nw, nh))
        final  = pygame.Surface(target_size, pygame.SRCALPHA)
        final.blit(scaled, scaled.get_rect(midbottom=(tw // 2, th)).topleft)
        return final

    except Exception as exc:
        print(f"[utils] extract_full_sprite_cell error: {exc}")
        fb = pygame.Surface(target_size, pygame.SRCALPHA)
        fb.fill((100, 0, 0, 180))
        return fb


def clean_and_scale_sprite(
    surface:     pygame.Surface,
    target_size: tuple,
    crop:        bool = True,
) -> pygame.Surface:
    """Clean faint alpha noise and scale, preserving aspect ratio."""
    try:
        cell = surface.copy()
        if crop:
            min_x, min_y =  cell.get_width(),  cell.get_height()
            max_x, max_y = -1, -1
            for cy in range(cell.get_height()):
                for cx in range(cell.get_width()):
                    cr, cg, cb, ca = cell.get_at((cx, cy))
                    if ca <= 10:
                        cell.set_at((cx, cy), (cr, cg, cb, 0))
                    else:
                        min_x = min(min_x, cx); min_y = min(min_y, cy)
                        max_x = max(max_x, cx); max_y = max(max_y, cy)
            if max_x >= min_x and max_y >= min_y:
                cell = cell.subsurface(
                    pygame.Rect(min_x, min_y, max_x-min_x+1, max_y-min_y+1)
                ).copy()

        cw, ch = cell.get_size()
        tw, th = target_size
        scale  = min(tw / cw, th / ch)
        nw, nh = max(1, int(cw * scale)), max(1, int(ch * scale))
        scaled = pygame.transform.smoothscale(cell, (nw, nh))
        final  = pygame.Surface(target_size, pygame.SRCALPHA)
        if crop:
            final.blit(scaled, scaled.get_rect(midbottom=(tw // 2, th)).topleft)
        else:
            final.blit(scaled, scaled.get_rect(center=(tw // 2, th // 2)).topleft)
        return final

    except Exception as exc:
        print(f"[utils] clean_and_scale_sprite error: {exc}")
        fb = pygame.Surface(target_size, pygame.SRCALPHA)
        fb.fill((80, 0, 80, 180))
        return fb


def make_directional_action_frames(
    frames:      list[pygame.Surface],
    directional: bool = True,
) -> dict:
    """
    Build per-direction frame lists from a set of right-facing frames.

    Returns:
        dict {0: down_frames, 1: left_frames, 2: right_frames, 3: up_frames}
    """
    right_frames = [center_on_canvas(f, C.PLAYER_ACTION_SIZE) for f in frames]
    if not directional:
        return {d: right_frames for d in range(len(C.PLAYER_DIRECTIONS))}

    return {
        0: [center_on_canvas(pygame.transform.rotate(f, -90), C.PLAYER_ACTION_SIZE) for f in frames],
        1: [center_on_canvas(pygame.transform.flip(f, True, False), C.PLAYER_ACTION_SIZE) for f in frames],
        2: right_frames,
        3: [center_on_canvas(pygame.transform.rotate(f, 90), C.PLAYER_ACTION_SIZE) for f in frames],
    }
