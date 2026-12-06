import numpy as np
from PIL import Image, ImageFilter


def degrade(image: Image.Image, kind: str, seed: int) -> tuple[Image.Image, dict]:
    rng = np.random.default_rng(seed)
    if kind == "rotation":
        angle = float(rng.choice([-1, 1]) * rng.uniform(1.0, 3.5))
        return image.rotate(angle, Image.Resampling.BICUBIC, expand=True, fillcolor="white"), {"angle_degrees": angle}
    if kind == "blur":
        radius = float(rng.uniform(1.1, 2.2))
        return image.filter(ImageFilter.GaussianBlur(radius)), {"radius": radius}
    if kind == "noise":
        sigma = float(rng.uniform(15, 35))
        pixels = np.asarray(image).astype(np.float32)
        noise = rng.normal(0, sigma, pixels.shape[:2])[..., None]
        return Image.fromarray(np.clip(pixels + noise, 0, 255).astype(np.uint8)), {"sigma": sigma}
    if kind == "low_resolution":
        width = int(rng.integers(480, 700))
        return image.resize((width, round(image.height * width / image.width)), Image.Resampling.LANCZOS), {"width": width}
    raise ValueError(f"Unknown degradation: {kind}")
