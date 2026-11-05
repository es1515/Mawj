"""
Logo & Icon Generator for Mawj (مَوْج)
Generates high-definition application logo PNG and Windows ICO.
"""

import os
from PIL import Image, ImageDraw, ImageFilter


def create_mawj_logo(size: int = 512) -> Image.Image:
    """Create a sleek, modern glowing soundwave logo for Mawj."""
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)

    # 1. Base Squircle / Rounded Card Background
    pad = int(size * 0.05)
    corner_radius = int(size * 0.22)
    bg_box = [pad, pad, size - pad, size - pad]

    # Draw dark glowing background
    bg_color = (18, 19, 28, 255)  # Dark glass surface #12131C
    border_color = (40, 48, 70, 255)
    draw.rounded_rectangle(bg_box, radius=corner_radius, fill=bg_color, outline=border_color, width=max(2, size // 100))

    # Inner subtle glow
    glow_box = [pad + int(size * 0.03), pad + int(size * 0.03), size - pad - int(size * 0.03), size - pad - int(size * 0.03)]
    draw.rounded_rectangle(glow_box, radius=int(corner_radius * 0.85), outline=(32, 38, 58, 200), width=max(1, size // 200))

    # 2. Glowing Waveform "M" Shape
    # 7 bars representing soundwave bars that form an M-wave pattern
    bar_heights = [0.35, 0.65, 0.45, 0.78, 0.45, 0.65, 0.35]
    num_bars = len(bar_heights)
    
    center_y = size / 2.0
    bar_width = int(size * 0.055)
    spacing = int(size * 0.045)
    total_width = num_bars * bar_width + (num_bars - 1) * spacing
    start_x = (size - total_width) / 2.0

    # Colors: Gradient from Cyan (#00f2fe) to Electric Purple (#9b51e0)
    def get_color(t: float):
        # t from 0.0 to 1.0
        r = int(0 * (1 - t) + 155 * t)
        g = int(242 * (1 - t) + 81 * t)
        b = int(254 * (1 - t) + 224 * t)
        return (r, g, b, 255)

    # First draw a glow layer
    glow_img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    glow_draw = ImageDraw.Draw(glow_img)

    for i, h_factor in enumerate(bar_heights):
        x = start_x + i * (bar_width + spacing)
        h = int(size * 0.55 * h_factor)
        y1 = center_y - h / 2.0
        y2 = center_y + h / 2.0
        r_col = get_color(i / (num_bars - 1))
        
        # Draw blurred glow on glow layer
        glow_draw.rounded_rectangle(
            [x - bar_width * 0.4, y1 - bar_width * 0.4, x + bar_width * 1.4, y2 + bar_width * 0.4],
            radius=int(bar_width * 0.8),
            fill=(r_col[0], r_col[1], r_col[2], 120)
        )

    glow_blurred = glow_img.filter(ImageFilter.GaussianBlur(radius=int(size * 0.05)))
    img = Image.alpha_composite(img, glow_blurred)
    draw = ImageDraw.Draw(img)

    # Now draw crisp sharp bars with rounded caps
    for i, h_factor in enumerate(bar_heights):
        x = start_x + i * (bar_width + spacing)
        h = int(size * 0.55 * h_factor)
        y1 = center_y - h / 2.0
        y2 = center_y + h / 2.0
        r_col = get_color(i / (num_bars - 1))
        
        draw.rounded_rectangle(
            [x, y1, x + bar_width, y2],
            radius=int(bar_width * 0.5),
            fill=r_col
        )

        # Highlight on top tip of each bar
        draw.ellipse(
            [x + bar_width * 0.2, y1 + bar_width * 0.2, x + bar_width * 0.8, y1 + bar_width * 0.8],
            fill=(255, 255, 255, 220)
        )

    return img


def generate_assets(output_dir: str):
    """Generate PNG and ICO assets."""
    os.makedirs(output_dir, exist_ok=True)
    logo_512 = create_mawj_logo(512)
    
    png_path = os.path.join(output_dir, "logo.png")
    logo_512.save(png_path, format="PNG")

    ico_path = os.path.join(output_dir, "logo.ico")
    icon_sizes = [(256, 256), (128, 128), (64, 64), (48, 48), (32, 32), (16, 16)]
    logo_512.save(ico_path, format="ICO", sizes=icon_sizes)

    return png_path, ico_path


if __name__ == "__main__":
    assets_dir = os.path.join(os.path.dirname(os.path.dirname(__file__)), "assets")
    p, i = generate_assets(assets_dir)
    print(f"Generated logo assets: {p}, {i}")

