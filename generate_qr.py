import os
import cv2
import numpy as np
import qrcode
from PIL import Image, ImageDraw, ImageFilter, ImageFont

URL = "https://yuxin.deepinferstudio.com/"
ROOT = os.path.dirname(os.path.abspath(__file__))
ASSETS = os.path.join(ROOT, "assets")

PURE_QR_PATH = os.path.join(ASSETS, "qrcode-yuxin.png")
CARD_QR_PATH = os.path.join(ASSETS, "invitation-qrcode-card.png")

FONT_SERIF_BOLD = r"C:\Windows\Fonts\STZHONGS.TTF"
FONT_SERIF_REG = r"C:\Windows\Fonts\STSONG.TTF"
FONT_SANS = r"C:\Windows\Fonts\msyh.ttc"


def draw_school_emblem(size=160):
    """Draw the 10-diamond colorful mountain emblem on a crisp white rounded badge."""
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)

    # Rounded white badge with subtle gold border
    pad = 4
    draw.rounded_rectangle(
        [pad, pad, size - pad, size - pad],
        radius=int(size * 0.22),
        fill=(255, 253, 248, 255),
        outline=(226, 193, 120, 255),
        width=4,
    )

    # 1+2+3+4 diamond pyramid centered
    cx = size / 2.0
    top_y = size * 0.21
    dx = size * 0.105
    dy = size * 0.125

    rows = [
        [(0, "#f7e342")],
        [(-1, "#a8da48"), (1, "#d0e545")],
        [(-2, "#3eb97d"), (0, "#62c769"), (2, "#46ba92")],
        [(-3, "#4ea7e3"), (-1, "#2f82c4"), (1, "#2769ab"), (3, "#439eda")],
    ]

    for r_idx, row in enumerate(rows):
        cy = top_y + (r_idx + 1) * dy
        for col_offset, color in row:
            px = cx + col_offset * dx
            pts = [
                (px, cy - dy * 0.92),
                (px + dx * 0.92, cy),
                (px, cy + dy * 0.92),
                (px - dx * 0.92, cy),
            ]
            draw.polygon(pts, fill=color)

    return img


def make_pure_qr(target_size=1024):
    qr = qrcode.QRCode(
        version=5,
        error_correction=qrcode.constants.ERROR_CORRECT_H,
        box_size=24,
        border=4,
    )
    qr.add_data(URL)
    qr.make(fit=True)

    base_qr = qr.make_image(fill_color="#0c2444", back_color="#ffffff").convert("RGBA")
    qr_px = base_qr.width

    # Add crisp center emblem (~15.5% width, well within 30% H error-correction budget)
    badge_size = int(qr_px * 0.155)
    badge = draw_school_emblem(badge_size)
    bx = (qr_px - badge_size) // 2
    by = (qr_px - badge_size) // 2
    base_qr.alpha_composite(badge, (bx, by))

    out = base_qr.resize((target_size, target_size), Image.Resampling.LANCZOS)
    out.convert("RGB").save(PURE_QR_PATH, "PNG", optimize=True)
    return out


def draw_gold_text(base_img, pos_center_x, y, text, font):
    """Render metallic gold gradient text with warm 3D shadow."""
    dummy = ImageDraw.Draw(base_img)
    bbox = dummy.textbbox((0, 0), text, font=font)
    tw = bbox[2] - bbox[0]
    th = bbox[3] - bbox[1]
    pad = 24
    w, h = tw + pad * 2, th + pad * 2

    mask = Image.new("L", (w, h), 0)
    mdraw = ImageDraw.Draw(mask)
    mdraw.text((pad - bbox[0], pad - bbox[1]), text, font=font, fill=255)

    # Shadow layer
    shadow = Image.new("RGBA", (w, h), (42, 24, 8, 0))
    s_alpha = mask.filter(ImageFilter.GaussianBlur(4))
    shadow.putalpha(s_alpha)

    # Vertical metallic gold gradient
    grad = Image.new("RGBA", (w, h))
    g_arr = np.zeros((h, w, 4), dtype=np.uint8)
    stops = [
        (0.0, (255, 248, 214)),
        (0.32, (246, 220, 144)),
        (0.58, (218, 170, 76)),
        (0.82, (244, 213, 134)),
        (1.0, (196, 142, 50)),
    ]
    for row in range(h):
        t = row / max(1, h - 1)
        for i in range(len(stops) - 1):
            t0, c0 = stops[i]
            t1, c1 = stops[i + 1]
            if t0 <= t <= t1:
                u = (t - t0) / max(1e-6, t1 - t0)
                rgb = [int(c0[k] * (1 - u) + c1[k] * u) for k in range(3)]
                g_arr[row, :, 0] = rgb[0]
                g_arr[row, :, 1] = rgb[1]
                g_arr[row, :, 2] = rgb[2]
                break
    grad = Image.fromarray(g_arr, mode="RGBA")
    grad.putalpha(mask)

    x = int(pos_center_x - w / 2)
    base_img.alpha_composite(shadow, (x, int(y - pad + 4)))
    base_img.alpha_composite(grad, (x, int(y - pad)))


def make_poster_card(qr_img):
    W, H = 1080, 1680
    bg_src = Image.open(os.path.join(ASSETS, "bg-main.jpg")).convert("RGBA")
    # Cover-crop to 1080x1680
    src_ratio = bg_src.width / bg_src.height
    dst_ratio = W / H
    if src_ratio > dst_ratio:
        new_h = H
        new_w = int(H * src_ratio)
    else:
        new_w = W
        new_h = int(W / src_ratio)
    bg = bg_src.resize((new_w, new_h), Image.Resampling.LANCZOS)
    left = (new_w - W) // 2
    top = (new_h - H) // 2
    card = bg.crop((left, top, left + W, top + H))

    draw = ImageDraw.Draw(card)

    f_school = ImageFont.truetype(FONT_SERIF_BOLD, 36)
    f_school_en = ImageFont.truetype(FONT_SANS, 16)
    f_kicker = ImageFont.truetype(FONT_SERIF_REG, 44)
    f_title = ImageFont.truetype(FONT_SERIF_BOLD, 92)
    f_sub = ImageFont.truetype(FONT_SERIF_BOLD, 33)
    f_tip = ImageFont.truetype(FONT_SERIF_BOLD, 34)
    f_url = ImageFont.truetype(FONT_SANS, 22)
    f_time = ImageFont.truetype(FONT_SERIF_BOLD, 46)
    f_place = ImageFont.truetype(FONT_SERIF_BOLD, 30)

    # Top-left school brand
    emblem_small = draw_school_emblem(100)
    # Draw transparent version of pyramid directly on top-left
    cx_e, top_e, dx_e, dy_e = 98, 56, 11.5, 11.5
    rows = [
        [(0, "#f7e342")],
        [(-1, "#a8da48"), (1, "#d0e545")],
        [(-2, "#3eb97d"), (0, "#62c769"), (2, "#46ba92")],
        [(-3, "#4ea7e3"), (-1, "#2f82c4"), (1, "#2769ab"), (3, "#439eda")],
    ]
    for r_idx, row in enumerate(rows):
        cy_e = top_e + (r_idx + 1) * dy_e
        for col_offset, color in row:
            px = cx_e + col_offset * dx_e
            pts = [(px, cy_e - 10.5), (px + 10.5, cy_e), (px, cy_e + 10.5), (px - 10.5, cy_e)]
            draw.polygon(pts, fill=color)

    draw.text((156, 62), "妙峰山民族学校", font=f_school, fill=(236, 215, 166, 255))
    draw.text((158, 106), "MIAOFENGSHAN MINZU SCHOOL", font=f_school_en, fill=(222, 208, 176, 225))

    # Hero titles
    kicker = "登 峰 · 向 阳"
    kb = draw.textbbox((0, 0), kicker, font=f_kicker)
    draw.text(((W - (kb[2] - kb[0])) / 2, 195), kicker, font=f_kicker, fill=(240, 222, 178, 255))

    draw_gold_text(card, W / 2, 268, "至日登峰·一阳来复", f_title)

    sub1 = "2026·妙峰山民族学校·首都师范大学附属育新学校"
    sub2 = "城乡“手拉手”艺术交流活动"
    for idx, line in enumerate([sub1, sub2]):
        sb = draw.textbbox((0, 0), line, font=f_sub)
        sx = (W - (sb[2] - sb[0])) / 2
        sy = 402 + idx * 52
        draw.text((sx, sy + 2), line, font=f_sub, fill=(8, 24, 48, 130))
        draw.text((sx, sy), line, font=f_sub, fill=(248, 243, 232, 255))

    # Translucent cream QR panel in center
    panel_w, panel_h = 610, 700
    px0 = (W - panel_w) // 2
    py0 = 548

    shadow_panel = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    sdraw = ImageDraw.Draw(shadow_panel)
    sdraw.rounded_rectangle(
        [px0, py0 + 14, px0 + panel_w, py0 + panel_h + 14],
        radius=36,
        fill=(48, 24, 8, 95),
    )
    shadow_panel = shadow_panel.filter(ImageFilter.GaussianBlur(18))
    card.alpha_composite(shadow_panel)

    panel = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    pdraw = ImageDraw.Draw(panel)
    pdraw.rounded_rectangle(
        [px0, py0, px0 + panel_w, py0 + panel_h],
        radius=36,
        fill=(255, 252, 245, 242),
        outline=(226, 190, 112, 255),
        width=3,
    )
    card.alpha_composite(panel)
    draw = ImageDraw.Draw(card)

    qr_disp_size = 490
    qr_resized = qr_img.resize((qr_disp_size, qr_disp_size), Image.Resampling.LANCZOS)
    qx = (W - qr_disp_size) // 2
    qy = py0 + 44
    card.alpha_composite(qr_resized, (qx, qy))
    draw = ImageDraw.Draw(card)

    tip_text = "微信 / 手机扫码查看电子邀请函"
    tb = draw.textbbox((0, 0), tip_text, font=f_tip)
    draw.text(((W - (tb[2] - tb[0])) / 2, qy + qr_disp_size + 28), tip_text, font=f_tip, fill=(24, 48, 82, 255))

    url_text = "yuxin.deepinferstudio.com"
    ub = draw.textbbox((0, 0), url_text, font=f_url)
    draw.text(((W - (ub[2] - ub[0])) / 2, qy + qr_disp_size + 80), url_text, font=f_url, fill=(132, 104, 62, 230))

    # Bottom schedule info (deep warm bronze for crisp contrast over golden snow glow)
    t_str = "09:30 — 19:40"
    tmb = draw.textbbox((0, 0), t_str, font=f_time)
    tx = (W - (tmb[2] - tmb[0])) / 2
    draw.text((tx, 1312 + 2), t_str, font=f_time, fill=(255, 246, 224, 175))
    draw.text((tx, 1312), t_str, font=f_time, fill=(92, 56, 22, 255))

    p1 = "09:30—16:30  |  琉璃渠村"
    p2 = "16:30—19:40  |  妙峰山民族学校"
    for i, p_str in enumerate([p1, p2]):
        pb = draw.textbbox((0, 0), p_str, font=f_place)
        px_t = (W - (pb[2] - pb[0])) / 2
        py_t = 1384 + i * 46
        draw.text((px_t, py_t + 2), p_str, font=f_place, fill=(255, 248, 232, 180))
        draw.text((px_t, py_t), p_str, font=f_place, fill=(92, 56, 22, 255))

    card.convert("RGB").save(CARD_QR_PATH, "PNG", optimize=True)


def verify_qr(path):
    # Read via numpy fromfile to handle any Windows path cleanly
    buf = np.fromfile(path, dtype=np.uint8)
    img = cv2.imdecode(buf, cv2.IMREAD_COLOR)
    det = cv2.QRCodeDetector()
    val, _, _ = det.detectAndDecode(img)
    if val != URL:
        # Try scaled version for high-res poster images
        small = cv2.resize(img, (0, 0), fx=0.5, fy=0.5, interpolation=cv2.INTER_AREA)
        val, _, _ = det.detectAndDecode(small)
    assert val == URL, f"QR decode mismatch on {path}: got {val!r}, expected {URL!r}"
    print(f"VERIFIED QR [{os.path.basename(path)}] -> {val}")


if __name__ == "__main__":
    qr_rgba = make_pure_qr(1024)
    make_poster_card(qr_rgba)
    verify_qr(PURE_QR_PATH)
    verify_qr(CARD_QR_PATH)
