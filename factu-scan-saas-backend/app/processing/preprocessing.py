"""Page preparation that avoids amplifying scan grain with local contrast."""
import cv2
import numpy as np


def prepare_grayscale(image):
    gray = cv2.cvtColor(np.asarray(image.convert("RGB")), cv2.COLOR_RGB2GRAY)
    if min(gray.shape) < 1200:
        scale = min(2, 1200 / min(gray.shape))
        gray = cv2.resize(gray, None, fx=scale, fy=scale, interpolation=cv2.INTER_CUBIC)
    return gray


def noise_level(gray):
    smooth = cv2.medianBlur(gray, 3)
    background = smooth >= 180
    if not background.any():
        return 0.0
    # Most bright page-background pixels should be locally smooth. Foreground
    # edges occupy too little area to make a clean page look grainy.
    return float(np.median(cv2.absdiff(gray, smooth)[background]))


def primary_image(gray):
    # Preserve a successful existing read. Noise suppression is a recovery pass,
    # since smoothing a readable page can damage an identifier or decimal point.
    return cv2.createCLAHE(clipLimit=2, tileGridSize=(8, 8)).apply(gray)


def fallback_images(gray):
    if noise_level(gray) >= 3:
        yield cv2.medianBlur(gray, 3)
    yield gray  # Preserve fine punctuation and decimal separators.
    smooth = cv2.GaussianBlur(gray, (3, 3), 0)
    yield cv2.threshold(smooth, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)[1]
