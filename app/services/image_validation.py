from io import BytesIO

import cv2
import numpy as np
from PIL import Image, UnidentifiedImageError


ALLOWED_EXTENSIONS = {"jpg", "jpeg", "png"}
ALLOWED_MIME_TYPES = {"image/jpeg", "image/png"}
MAX_IMAGE_DIMENSION = 10000
MAX_IMAGE_PIXELS = 40_000_000


class InvalidImage(ValueError):
    pass


def validate_image(data: bytes, filename: str, content_type: str) -> tuple[str, int, int]:
    extension = filename.rsplit(".", 1)[-1].lower() if "." in filename else ""
    if extension not in ALLOWED_EXTENSIONS or content_type.lower() not in ALLOWED_MIME_TYPES:
        raise InvalidImage("Upload a JPG, JPEG, or PNG image.")
    try:
        with Image.open(BytesIO(data)) as image:
            image.verify()
        with Image.open(BytesIO(data)) as image:
            image_format = image.format
            width, height = image.size
    except (UnidentifiedImageError, OSError, Image.DecompressionBombError) as error:
        raise InvalidImage("The uploaded file is not a valid image.") from error
    if image_format not in {"JPEG", "PNG"} or not width or not height:
        raise InvalidImage("The uploaded file is not a valid JPG, JPEG, or PNG image.")
    if width > MAX_IMAGE_DIMENSION or height > MAX_IMAGE_DIMENSION:
        raise InvalidImage("Image dimensions must not exceed 10,000 pixels per side.")
    if width * height > MAX_IMAGE_PIXELS:
        raise InvalidImage("The image has too many pixels to process safely.")
    decoded = cv2.imdecode(np.frombuffer(data, dtype=np.uint8), cv2.IMREAD_UNCHANGED)
    if decoded is None:
        raise InvalidImage("The image could not be decoded.")
    actual_mime = "image/png" if image_format == "PNG" else "image/jpeg"
    if content_type.lower() != actual_mime:
        raise InvalidImage("The image content does not match its declared file type.")
    return actual_mime, width, height
