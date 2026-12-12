import os
import cv2
import numpy as np
import qrcode
from PIL import Image, ImageDraw, ImageFilter, ImageFont

URL = "https://yuxin-winter-solstice-ow2yx71jjei.qoder.zone/"
ROOT = os.path.dirname(os.path.abspath(__file__))
ASSETS = os.path.join(ROOT, "assets")

PURE_QR_PATH = os.path.join(ASSETS, "qrcode-yuxin.png")
CARD_QR_PATH = os.path.join(ASSETS, "invitation-qrcode-card.png")

SCRATCH_FONTS = r"C:\Users\23303\.gemini\antigravity\brain\e28ca001-06a3-4535-bad4-26a4c02d1d24\scratch\fonts"
FONT_ART = os.path.join(SCRATCH_FONTS, "MaShanZheng-Regular.ttf")
FONT_ROUND_MED = os.path.join(SCRATCH_FONTS, "ZenMaruGothicSC-Medium.ttf")
FONT_ROUND_REG = os.path.join(SCRATCH_FONTS, "ZenMaruGothicSC-Regular.ttf")
FONT_FALLBACK_SANS = r"C:\Windows\Fonts\msyh.ttc"

LOGO_POLYS = [
    ("#fabf1b", [(208, 1), (232, 1), (262, 56), (220, 119), (178, 56)]),
    ("#6eb92b", [(87, 81), (105, 81), (131, 119), (89, 167), (51, 130)]),
    ("#6eb92b", [(178, 56), (220, 119), (175, 166), (131, 119)]),
    ("#6eb92b", [(262, 56), (309, 119), (265, 166), (220, 119)]),
    ("#6eb92b", [(335, 81), (353, 81), (389, 130), (351, 167), (309, 119)]),
    ("#2ca7d1", [(51, 130), (89, 167), (40, 209), (1, 179)]),
    ("#2ca7d1", [(389, 130), (439, 179), (400, 209), (351, 167)]),
    ("#3389c4", [(131, 119), (175, 166), (132, 205), (89, 167)]),
    ("#3389c4", [(220, 119), (265, 166), (220, 205), (175, 166)]),
    ("#3389c4", [(309, 119), (351, 167), (308, 205), (265, 166)]),
    ("#296299", [(89, 167), (132, 205), (84, 238), (40, 209)]),
    ("#296299", [(175, 166), (220, 205), (177, 235), (132, 205)]),
    ("#296299", [(265, 166), (308, 205), (263, 235), (220, 205)]),
    ("#296299", [(351, 167), (400, 209), (356, 238), (308, 205)]),
]


def draw_logo_vector(draw, x0, y0, width):
    """Draw the exact 1:1 440x240 school mountain emblem."""
    scale = width / 440.0
    for color, pts in LOGO_POLYS:
        scaled = [(x0 + px * scale, y0 + py * scale) for px, py in pts]
        draw.polygon(scaled, fill=color)


def draw_school_emblem(size=160):
    """Draw the 1:1 school mountain emblem on a crisp white rounded badge."""
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)

    pad = 4
    draw.rounded_rectangle(
        [pad, pad, size - pad, size - pad],
        radius=int(size * 0.22),
        fill=(255, 255, 255, 255),
        outline=(214, 232, 244, 255),
        width=4,
    )

    logo_w = size * 0.78
    logo_h = logo_w * (240.0 / 440.0)
    draw_logo_vector(draw, (size - logo_w) / 2.0, (size - logo_h) / 2.0, logo_w)
    return img


def make_pure_qr(target_size=1024):
    qr = qrcode.QRCode(
        version=None,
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


def draw_moonlight_title_with_dot(base_img, pos_center_x, y, left_text, right_text, font):
    """Render two calligraphy halves separated by a crisp circular center dot."""
    dummy = ImageDraw.Draw(base_img)
    lb = dummy.textbbox((0, 0), left_text, font=font)
    rb = dummy.textbbox((0, 0), right_text, font=font)
    lw, lh = lb[2] - lb[0], lb[3] - lb[1]
    rw, rh = rb[2] - rb[0], rb[3] - rb[1]
    dot_gap = 64
    dot_r = 7
    tw = lw + dot_gap + rw
    th = max(lh, rh)
    pad = 28
    w, h = tw + pad * 2, th + pad * 2

    mask = Image.new("L", (w, h), 0)
    mdraw = ImageDraw.Draw(mask)
    mdraw.text((pad - lb[0], pad - lb[1]), left_text, font=font, fill=255)
    dot_cx = pad + lw + dot_gap / 2.0
    dot_cy = pad + th * 0.52
    mdraw.ellipse([dot_cx - dot_r, dot_cy - dot_r, dot_cx + dot_r, dot_cy + dot_r], fill=255)
    mdraw.text((pad + lw + dot_gap - rb[0], pad - rb[1]), right_text, font=font, fill=255)

    shadow = Image.new("RGBA", (w, h), (8, 28, 56, 0))
    s_alpha = mask.filter(ImageFilter.GaussianBlur(6))
    shadow.putalpha(s_alpha)

    g_arr = np.zeros((h, w, 4), dtype=np.uint8)
    stops = [
        (0.0, (255, 255, 255)),
        (0.5, (245, 253, 255)),
        (1.0, (215, 242, 236)),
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

    f_school = ImageFont.truetype(FONT_ROUND_MED, 38)
    f_school_en = ImageFont.truetype(FONT_ROUND_REG, 16)
    f_kicker = ImageFont.truetype(FONT_ROUND_MED, 44)
    f_title = ImageFont.truetype(FONT_ART, 102)
    f_sub = ImageFont.truetype(FONT_ROUND_MED, 33)
    f_tip = ImageFont.truetype(FONT_ROUND_MED, 33)
    f_url = ImageFont.truetype(FONT_FALLBACK_SANS, 20)
    f_time = ImageFont.truetype(FONT_ROUND_MED, 48)
    f_place = ImageFont.truetype(FONT_ROUND_MED, 31)

    # Top-left 1:1 school brand
    draw_logo_vector(draw, 54, 58, 126)
    draw.text((196, 56), "妙峰山民族学校", font=f_school, fill=(255, 255, 255, 255))
    draw.text((198, 104), "MIAOFENGSHAN MINZU SCHOOL", font=f_school_en, fill=(240, 248, 255, 230))

    # Hero titles
    kicker = "登 峰 · 向 阳"
    kb = draw.textbbox((0, 0), kicker, font=f_kicker)
    draw.text(((W - (kb[2] - kb[0])) / 2, 195), kicker, font=f_kicker, fill=(242, 249, 255, 245))

    draw_moonlight_title_with_dot(card, W / 2, 266, "至日登峰", "一阳来复", f_title)

    sub1 = "2026·妙峰山民族学校·首都师范大学附属育新学校"
    sub2 = "城乡“手拉手”艺术交流活动"
    for idx, line in enumerate([sub1, sub2]):
        sb = draw.textbbox((0, 0), line, font=f_sub)
        sx = (W - (sb[2] - sb[0])) / 2
        sy = 402 + idx * 52
        draw.text((sx, sy + 2), line, font=f_sub, fill=(8, 24, 48, 130))
        draw.text((sx, sy), line, font=f_sub, fill=(255, 255, 255, 250))

    # Translucent frost-white QR panel in center
    panel_w, panel_h = 620, 706
    px0 = (W - panel_w) // 2
    py0 = 546

    shadow_panel = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    sdraw = ImageDraw.Draw(shadow_panel)
    sdraw.rounded_rectangle(
        [px0, py0 + 14, px0 + panel_w, py0 + panel_h + 14],
        radius=36,
        fill=(12, 34, 62, 90),
    )
    shadow_panel = shadow_panel.filter(ImageFilter.GaussianBlur(18))
    card.alpha_composite(shadow_panel)

    panel = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    pdraw = ImageDraw.Draw(panel)
    pdraw.rounded_rectangle(
        [px0, py0, px0 + panel_w, py0 + panel_h],
        radius=36,
        fill=(255, 255, 255, 244),
        outline=(214, 234, 246, 255),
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
    draw.text(((W - (tb[2] - tb[0])) / 2, qy + qr_disp_size + 28), tip_text, font=f_tip, fill=(24, 52, 82, 255))

    url_text = "yuxin-winter-solstice-ow2yx71jjei.qoder.zone"
    ub = draw.textbbox((0, 0), url_text, font=f_url)
    draw.text(((W - (ub[2] - ub[0])) / 2, qy + qr_disp_size + 82), url_text, font=f_url, fill=(76, 108, 138, 230))

    # Bottom schedule info (deep pine-ink for crisp contrast)
    t_str = "09:30 — 19:40"
    tmb = draw.textbbox((0, 0), t_str, font=f_time)
    tx = (W - (tmb[2] - tmb[0])) / 2
    draw.text((tx, 1312 + 2), t_str, font=f_time, fill=(255, 255, 255, 190))
    draw.text((tx, 1312), t_str, font=f_time, fill=(36, 62, 86, 255))

    p1 = "09:30—16:30  |  琉璃渠村"
    p2 = "16:30—19:40  |  妙峰山民族学校"
    for i, p_str in enumerate([p1, p2]):
        pb = draw.textbbox((0, 0), p_str, font=f_place)
        px_t = (W - (pb[2] - pb[0])) / 2
        py_t = 1384 + i * 48
        draw.text((px_t, py_t + 2), p_str, font=f_place, fill=(255, 255, 255, 195))
        draw.text((px_t, py_t), p_str, font=f_place, fill=(36, 62, 86, 255))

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
