"""High-retention kinetic karaoke captions synced to speech word timings."""

from typing import List
import cairo

from .draw import rounded_rect, set_hex
from .tts import WordTiming


def draw_kinetic_captions(
    ctx: cairo.Context,
    words: List[WordTiming],
    local_t: float,
    w: int,
    h: int,
    accent_hex: str = "#FBBF24",
    is_short: bool = True,
    y_center: float = 0.0,
):
    if not words or local_t < 0:
        return

    # Find active word index
    active_idx = -1
    for i, wt in enumerate(words):
        if wt.start <= local_t <= wt.end + 0.08:
            active_idx = i
            break
    if active_idx == -1:
        if local_t > words[-1].end + 0.15:
            return
        active_idx = max(0, min(len(words) - 1, sum(1 for wt in words if wt.start <= local_t) - 1))

    chunk_size = 4 if is_short else 7
    chunk_idx = active_idx // chunk_size
    chunk = words[chunk_idx * chunk_size : (chunk_idx + 1) * chunk_size]
    if not chunk:
        return

    font_size = 54 if is_short else 40
    cy = y_center if y_center > 0 else (h * 0.81 if is_short else h * 0.90)

    ctx.save()
    ctx.select_font_face("DejaVu Sans", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
    ctx.set_font_size(font_size)

    space_w = ctx.text_extents(" ").x_advance + 4
    widths = [ctx.text_extents(wt.word).width for wt in chunk]
    total_w = sum(widths) + space_w * (len(chunk) - 1)

    # Auto-shrink slightly if line is wide
    max_w = w * (0.86 if is_short else 0.78)
    if total_w > max_w:
        scale = max_w / total_w
        font_size *= scale
        ctx.set_font_size(font_size)
        space_w = ctx.text_extents(" ").x_advance + 3
        widths = [ctx.text_extents(wt.word).width for wt in chunk]
        total_w = sum(widths) + space_w * (len(chunk) - 1)

    pad_x = 26 if is_short else 24
    pad_y = 16 if is_short else 13
    box_w = total_w + pad_x * 2
    box_h = font_size + pad_y * 2
    bx = (w - box_w) / 2.0
    by = cy - box_h / 2.0

    # Frosted dark backdrop pill
    rounded_rect(ctx, bx, by, box_w, box_h, 18)
    set_hex(ctx, "#050914", 0.84)
    ctx.fill_preserve()
    set_hex(ctx, accent_hex, 0.35)
    ctx.set_line_width(2.0)
    ctx.stroke()

    cur_x = bx + pad_x
    baseline_y = by + box_h / 2.0 + font_size * 0.34
    for idx_in_chunk, (wt, ww) in enumerate(zip(chunk, widths)):
        global_i = chunk_idx * chunk_size + idx_in_chunk
        is_active = global_i == active_idx
        if is_active:
            rounded_rect(ctx, cur_x - 8, by + 7, ww + 16, box_h - 14, 11)
            set_hex(ctx, accent_hex, 1.0)
            ctx.fill()
            set_hex(ctx, "#090D16", 1.0)
        else:
            set_hex(ctx, "#F8FAFC", 0.94)
        ext = ctx.text_extents(wt.word)
        ctx.move_to(cur_x - ext.x_bearing, baseline_y)
        ctx.show_text(wt.word)
        cur_x += ww + space_w

    ctx.restore()
