"""
Draws the TorqueBay application mark and writes every asset
the installer and the window need: a multi-resolution .ico, PNGs for the
splash screen and the installer sidebar.

The mark: a dark rounded tile, a stylised car silhouette, and three orange
speed lines beneath it, suggesting torque and motion.
"""
import pathlib

from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = pathlib.Path(__file__).resolve().parent.parent
BUILD = ROOT / "desktop" / "build"
BUILD.mkdir(parents=True, exist_ok=True)

CHARCOAL = (27, 31, 38, 255)
CHARCOAL_DEEP = (14, 16, 19, 255)
ORANGE = (255, 107, 26, 255)
ORANGE_LIGHT = (255, 145, 82, 255)
WHITE = (242, 244, 247, 255)
GREY = (154, 163, 175, 255)

S = 1024           # draw large, downsample for crisp edges
SS = 4             # supersampling factor for the icon tile


def lerp(a, b, t):
    return tuple(int(round(a[i] + (b[i] - a[i]) * t)) for i in range(4))


def rounded_tile(size, radius_ratio=0.22):
    """The dark tile the mark sits on, with a subtle vertical sheen."""
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    radius = int(size * radius_ratio)
    draw.rounded_rectangle([0, 0, size - 1, size - 1], radius=radius, fill=CHARCOAL)

    # Sheen: lighten the top third very slightly so the tile is not flat.
    sheen = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    sdraw = ImageDraw.Draw(sheen)
    for y in range(size // 2):
        t = 1 - (y / (size / 2))
        sdraw.line([(0, y), (size, y)], fill=(255, 255, 255, int(14 * t)))
    mask = Image.new("L", (size, size), 0)
    ImageDraw.Draw(mask).rounded_rectangle(
        [0, 0, size - 1, size - 1], radius=radius, fill=255)
    img = Image.alpha_composite(img, Image.composite(
        sheen, Image.new("RGBA", (size, size), (0, 0, 0, 0)), mask))
    return img


def gradient_bar(draw, x0, y0, x1, y1, radius, t0, t1):
    """A horizontal orange bar shaded from light to deep across its length."""
    steps = max(int(x1 - x0), 1)
    for i in range(steps):
        t = t0 + (t1 - t0) * (i / steps)
        colour = lerp(ORANGE_LIGHT, ORANGE, t)
        draw.line([(x0 + i, y0), (x0 + i, y1)], fill=colour)
    # Round the ends by masking.
    return radius


def draw_mark(size):
    """The complete mark at the given pixel size."""
    img = rounded_tile(size)
    draw = ImageDraw.Draw(img)
    u = size / 128.0        # the SVG was authored on a 128 unit grid

    def px(v):
        return int(round(v * u))

    # --- the three speed lines, longest first ---------------------------
    # The trailing two read as motion lines; keep them bright enough to stay
    # orange against the dark tile rather than going muddy brown.
    bars = [
        (14, 58, 114, 65, 1.0),
        (14, 72, 78, 77, 0.80),
        (14, 83, 52, 87, 0.55),
    ]
    for bx0, by0, bx1, by1, alpha in bars:
        bar = Image.new("RGBA", (size, size), (0, 0, 0, 0))
        bdraw = ImageDraw.Draw(bar)
        x0, y0, x1, y1 = px(bx0), px(by0), px(bx1), px(by1)
        radius = (y1 - y0) // 2
        for i in range(max(x1 - x0, 1)):
            t = i / max(x1 - x0, 1)
            bdraw.line([(x0 + i, y0), (x0 + i, y1)],
                       fill=lerp(ORANGE_LIGHT, ORANGE, t))
        # Mask to a rounded rectangle so the ends are not square.
        mask = Image.new("L", (size, size), 0)
        ImageDraw.Draw(mask).rounded_rectangle([x0, y0, x1, y1], radius=radius, fill=255)
        faded = Image.new("RGBA", (size, size), (0, 0, 0, 0))
        faded.paste(bar, (0, 0), mask)
        if alpha < 1.0:
            alpha_channel = faded.getchannel("A").point(lambda v: int(v * alpha))
            faded.putalpha(alpha_channel)
        img = Image.alpha_composite(img, faded)

    draw = ImageDraw.Draw(img)

    # --- the car silhouette ----------------------------------------------
    width = max(px(5), 2)
    roof = [
        (px(22), px(50)),
        (px(34), px(32)),
        (px(38), px(28)),
        (px(42), px(28)),
        (px(78), px(28)),
        (px(84), px(29)),
        (px(88), px(33)),
        (px(100), px(50)),
    ]
    draw.line(roof, fill=WHITE, width=width, joint="curve")

    # Wheels
    for cx in (42, 86):
        r = px(6)
        draw.ellipse([px(cx) - r, px(50) - r, px(cx) + r, px(50) + r], fill=WHITE)

    return img


def make_icon():
    """A .ico holding every size Windows asks for."""
    master = draw_mark(S)
    sizes = [256, 128, 96, 64, 48, 40, 32, 24, 20, 16]
    frames = []
    for s in sizes:
        # Supersample down from the master for clean small sizes.
        frame = master.resize((s, s), Image.LANCZOS)
        if s <= 32:
            # Tiny sizes lose the car outline; sharpen so it stays readable.
            frame = frame.filter(ImageFilter.UnsharpMask(radius=1, percent=90, threshold=2))
        frames.append(frame)

    ico_path = BUILD / "icon.ico"
    frames[0].save(ico_path, format="ICO",
                   sizes=[(s, s) for s in sizes],
                   append_images=frames[1:])
    print("wrote", ico_path)

    png_path = BUILD / "icon.png"
    master.resize((512, 512), Image.LANCZOS).save(png_path)
    print("wrote", png_path)

    # The React app and the Spring static folder both serve this.
    web_icon = ROOT / "frontend" / "public" / "app-icon.png"
    master.resize((256, 256), Image.LANCZOS).save(web_icon)
    print("wrote", web_icon)


def make_splash():
    """The splash image shown while the service starts."""
    w, h = 520, 320
    img = Image.new("RGBA", (w, h), CHARCOAL_DEEP)
    draw = ImageDraw.Draw(img)

    # A soft orange glow behind the mark, so the window does not look flat.
    glow = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    gdraw = ImageDraw.Draw(glow)
    gdraw.ellipse([w // 2 - 200, -130, w // 2 + 200, 170], fill=(255, 107, 26, 46))
    glow = glow.filter(ImageFilter.GaussianBlur(58))
    img = Image.alpha_composite(img, glow)

    mark = draw_mark(512).resize((88, 88), Image.LANCZOS)
    img.paste(mark, (w // 2 - 44, 46), mark)

    draw = ImageDraw.Draw(img)

    def font(size, bold=False):
        for name in (("segoeuib.ttf", "arialbd.ttf") if bold else ("segoeui.ttf", "arial.ttf")):
            try:
                return ImageFont.truetype(name, size)
            except OSError:
                continue
        return ImageFont.load_default()

    def centred(text, y, f, fill):
        bbox = draw.textbbox((0, 0), text, font=f)
        draw.text(((w - (bbox[2] - bbox[0])) / 2, y), text, font=f, fill=fill)

    centred("TorqueBay", 154, font(27, bold=True), WHITE)
    centred("Workshop Management", 190, font(14), GREY)
    centred("Run the whole workshop from one screen", 210, font(12), (92, 100, 111, 255))

    # The progress track; the moving bar is animated in CSS over the top.
    draw.rounded_rectangle([w // 2 - 90, 252, w // 2 + 90, 256], radius=2,
                           fill=(34, 38, 45, 255))

    centred("Starting the workshop service", 274, font(11), (92, 100, 111, 255))

    path = BUILD / "splash.png"
    img.convert("RGB").save(path)
    print("wrote", path)


def make_installer_sidebar():
    """NSIS shows a 164x314 bitmap on the welcome and finish pages."""
    w, h = 164, 314
    img = Image.new("RGBA", (w, h), CHARCOAL_DEEP)

    glow = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    ImageDraw.Draw(glow).ellipse([-70, 150, 234, 420], fill=(255, 107, 26, 70))
    img = Image.alpha_composite(img, glow.filter(ImageFilter.GaussianBlur(44)))

    mark = draw_mark(512).resize((84, 84), Image.LANCZOS)
    img.paste(mark, (w // 2 - 42, 58), mark)

    draw = ImageDraw.Draw(img)

    def font(size, bold=False):
        for name in (("segoeuib.ttf", "arialbd.ttf") if bold else ("segoeui.ttf", "arial.ttf")):
            try:
                return ImageFont.truetype(name, size)
            except OSError:
                continue
        return ImageFont.load_default()

    def centred(text, y, f, fill):
        bbox = draw.textbbox((0, 0), text, font=f)
        draw.text(((w - (bbox[2] - bbox[0])) / 2, y), text, font=f, fill=fill)

    centred("Torque", 160, font(18, bold=True), WHITE)
    centred("Bay", 180, font(18, bold=True), WHITE)
    centred("Workshop", 212, font(10), GREY)
    centred("Management", 226, font(10), GREY)

    draw.rounded_rectangle([w // 2 - 28, 248, w // 2 + 28, 251], radius=2, fill=ORANGE)

    path = BUILD / "installer-sidebar.bmp"
    img.convert("RGB").save(path, format="BMP")
    print("wrote", path)

    header = Image.new("RGB", (150, 57), (14, 16, 19))
    hmark = draw_mark(512).resize((40, 40), Image.LANCZOS)
    header.paste(hmark, (8, 8), hmark)
    hdraw = ImageDraw.Draw(header)
    hdraw.text((56, 14), "TorqueBay", font=font(13, bold=True), fill=WHITE)
    hdraw.text((56, 31), "Workshop management", font=font(9), fill=GREY)
    header_path = BUILD / "installer-header.bmp"
    header.save(header_path, format="BMP")
    print("wrote", header_path)


if __name__ == "__main__":
    make_icon()
    make_splash()
    make_installer_sidebar()
    print("All icon assets written to", BUILD)
