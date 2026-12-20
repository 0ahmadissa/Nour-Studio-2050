from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageFont


def apply_adjustments(
    image: Image.Image,
    brightness: float = 1.0,
    contrast: float = 1.0,
    color: float = 1.0,
    sharpness: float = 1.0,
) -> Image.Image:
    """تعديل السطوع والتباين وتشبع الألوان والحدة."""
    img = ImageEnhance.Brightness(image).enhance(brightness)
    img = ImageEnhance.Contrast(img).enhance(contrast)
    img = ImageEnhance.Color(img).enhance(color)
    img = ImageEnhance.Sharpness(img).enhance(sharpness)
    return img


def auto_hall_light_balance(image: Image.Image) -> Image.Image:
    """موازنة ناعمة لإضاءة القاعات وتخفيف الظلال."""
    rgb = image.convert("RGB")
    soft = rgb.filter(ImageFilter.GaussianBlur(radius=18))
    arr = np.array(rgb, dtype=np.float32)
    soft_arr = np.array(soft, dtype=np.float32)
    lift = np.clip((128.0 - soft_arr) / 128.0, 0.0, 1.0) * 18.0
    balanced = np.clip(arr + lift * 0.45, 0, 255).astype(np.uint8)
    return Image.fromarray(balanced)


def smart_skin_smooth(image: Image.Image, strength: float = 0.35) -> Image.Image:
    """تنعيم بشرة ناعم يحافظ على ملامح الوجه والفستان."""
    strength = max(0.0, min(1.0, strength))
    if strength == 0.0:
        return image

    rgb = image.convert("RGB")
    blurred = rgb.filter(ImageFilter.GaussianBlur(radius=4))
    arr = np.array(rgb, dtype=np.float32)
    blur_arr = np.array(blurred, dtype=np.float32)

    diff = np.mean(np.abs(arr - blur_arr), axis=2, keepdims=True)
    edge_mask = np.clip(1.0 - (diff / 35.0), 0.0, 1.0)
    blend_factor = strength * edge_mask

    result = np.clip(arr * (1.0 - blend_factor) + blur_arr * blend_factor, 0, 255)
    return Image.fromarray(result.astype(np.uint8))


def apply_mood_2050(image: Image.Image, mood: str) -> Image.Image:
    """تطبيق أمزجة سينمائية جاهزة لصور الأعراس."""
    if mood == "Royal Gold":
        img = auto_hall_light_balance(image)
        img = apply_adjustments(img, brightness=1.05, contrast=1.10, color=1.12, sharpness=1.12)
        arr = np.array(img, dtype=np.float32)
        arr[:, :, 0] = np.clip(arr[:, :, 0] * 1.08, 0, 255)
        arr[:, :, 1] = np.clip(arr[:, :, 1] * 1.02, 0, 255)
        arr[:, :, 2] = np.clip(arr[:, :, 2] * 0.90, 0, 255)
        return Image.fromarray(arr.astype(np.uint8))

    if mood == "Cloud White":
        img = auto_hall_light_balance(image)
        return apply_adjustments(img, brightness=1.12, contrast=1.04, color=1.05, sharpness=1.10)

    if mood == "Film 2050":
        img = apply_adjustments(image, brightness=1.02, contrast=1.14, color=1.08, sharpness=1.15)
        arr = np.array(img, dtype=np.float32)
        arr[:, :, 0] = np.clip(arr[:, :, 0] * 1.04 + 4, 0, 255)
        arr[:, :, 2] = np.clip(arr[:, :, 2] * 1.05 + 6, 0, 255)
        return Image.fromarray(arr.astype(np.uint8))

    if mood == "Timeless Mono":
        gray = image.convert("L")
        gray = ImageEnhance.Contrast(gray).enhance(1.22)
        return gray.convert("RGB")

    return image


def add_watermark(
    base_image: Image.Image,
    logo_path: str,
    scale: float = 0.16,
    opacity: float = 0.85,
    margin: int = 32,
    position: str = "bottom_right",
) -> Image.Image:
    """إضافة شعار نور بشفافية ومكان قابل للتخصيص."""
    if not logo_path or not Path(logo_path).exists():
        return base_image

    base = base_image.convert("RGBA")
    logo = Image.open(logo_path).convert("RGBA")

    target_w = max(48, int(base.width * scale))
    ratio = target_w / logo.width
    target_h = int(logo.height * ratio)
    logo = logo.resize((target_w, target_h), Image.Resampling.LANCZOS)

    alpha = logo.split()[3].point(lambda p: int(p * max(0.0, min(1.0, opacity))))
    logo.putalpha(alpha)

    positions = {
        "bottom_right": (base.width - target_w - margin, base.height - target_h - margin),
        "bottom_left": (margin, base.height - target_h - margin),
        "top_right": (base.width - target_w - margin, margin),
        "top_left": (margin, margin),
        "center": ((base.width - target_w) // 2, (base.height - target_h) // 2),
    }
    pos_x, pos_y = positions.get(position, positions["bottom_right"])
    base.paste(logo, (max(0, pos_x), max(0, pos_y)), logo)
    return base.convert("RGB")


def fit_story_with_blur(image: Image.Image, target_size: tuple[int, int] = (1080, 1920)) -> Image.Image:
    """تجهيز نسخة ستوري 9:16 بجوانب مغبشة أنيقة دون قص تفاصيل الصورة."""
    target_w, target_h = target_size
    bg = image.resize((target_w, target_h), Image.Resampling.LANCZOS).filter(
        ImageFilter.GaussianBlur(radius=38)
    )
    bg = ImageEnhance.Brightness(bg).enhance(0.72)

    fg = image.copy()
    fg.thumbnail((target_w - 40, target_h - 120), Image.Resampling.LANCZOS)
    x = (target_w - fg.width) // 2
    y = (target_h - fg.height) // 2
    bg.paste(fg, (x, y))
    return bg


def add_subtle_date(
    image: Image.Image,
    date_text: str,
    opacity: float = 0.22,
    position: str = "bottom_left",
    margin: int = 28,
) -> Image.Image:
    """إضافة تاريخ شبه مخفي اختياري بأي صيغة."""
    text = (date_text or "").strip()
    if not text:
        return image

    base = image.convert("RGBA")
    overlay = Image.new("RGBA", base.size, (0, 0, 0, 0))
    draw = ImageDraw.Draw(overlay)

    font_size = max(18, int(min(base.width, base.height) * 0.024))
    font = None
    for font_path in (
        "/System/Library/Fonts/Supplemental/Arial.ttf",
        "/Library/Fonts/Arial.ttf",
        "/System/Library/Fonts/Helvetica.ttc",
    ):
        if Path(font_path).exists():
            try:
                font = ImageFont.truetype(font_path, font_size)
                break
            except Exception:
                pass
    if font is None:
        font = ImageFont.load_default()

    bbox = draw.textbbox((0, 0), text, font=font)
    tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]

    positions = {
        "bottom_left": (margin, base.height - th - margin),
        "bottom_right": (base.width - tw - margin, base.height - th - margin),
        "top_left": (margin, margin),
        "top_right": (base.width - tw - margin, margin),
    }
    x, y = positions.get(position, positions["bottom_left"])

    alpha = int(max(0.05, min(0.6, opacity)) * 255)
    draw.text((x + 1, y + 1), text, font=font, fill=(0, 0, 0, int(alpha * 0.6)))
    draw.text((x, y), text, font=font, fill=(245, 240, 225, alpha))

    return Image.alpha_composite(base, overlay).convert("RGB")