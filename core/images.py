"""
Otimização automática de imagens enviadas pelo painel.

Toda foto enviada é:
  * girada corretamente (EXIF do celular);
  * redimensionada para um tamanho máximo;
  * comprimida (JPEG progressivo, ou WebP quando tem transparência);
  * salva sem metadados (mais leve e mais privado).
"""
from io import BytesIO
from pathlib import Path

from django.core.files.base import ContentFile
from PIL import Image, ImageOps

JPEG_QUALITY = 82
WEBP_QUALITY = 82


def _has_alpha(img: Image.Image) -> bool:
    if img.mode in ("RGBA", "LA"):
        return img.getchannel("A").getextrema()[0] < 255
    return img.mode == "P" and "transparency" in img.info


def optimize_image(uploaded, max_size: int = 1600) -> ContentFile:
    """Recebe um arquivo de imagem e devolve um ContentFile otimizado."""
    uploaded.seek(0)
    img = Image.open(uploaded)
    img = ImageOps.exif_transpose(img)
    img.thumbnail((max_size, max_size), Image.Resampling.LANCZOS)

    buffer = BytesIO()
    stem = Path(getattr(uploaded, "name", "imagem")).stem[:60] or "imagem"

    if _has_alpha(img):
        img = img.convert("RGBA")
        img.save(buffer, format="WEBP", quality=WEBP_QUALITY, method=6)
        name = f"{stem}.webp"
    else:
        img = img.convert("RGB")
        img.save(buffer, format="JPEG", quality=JPEG_QUALITY, optimize=True, progressive=True)
        name = f"{stem}.jpg"

    return ContentFile(buffer.getvalue(), name=name)


def optimize_field(field_file, max_size: int = 1600) -> None:
    """Otimiza um ImageField recém-enviado (ainda não salvo no disco)."""
    if field_file and not getattr(field_file, "_committed", True):
        optimized = optimize_image(field_file.file, max_size=max_size)
        field_file.save(optimized.name, optimized, save=False)


def make_thumbnail(source_field, max_size: int = 640) -> ContentFile:
    """Gera uma miniatura a partir de uma imagem já otimizada."""
    source_field.open("rb")
    try:
        return optimize_image(source_field.file, max_size=max_size)
    finally:
        source_field.close()
