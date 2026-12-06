import argparse
import hashlib
import json
from pathlib import Path
import random

from app.core.config import BACKEND_ROOT
from app.ml.dataset.content import LAYOUTS, content
from app.ml.dataset.degrade import degrade
from app.ml.dataset.render import render_pdf
from app.processing.documents import document_images

DEFAULT_DATASET = BACKEND_ROOT.parent / "datasets" / "synthetic-v1"
GENERATOR_VERSION = "factuscan-synthetic-v1"


def write_json(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def split_sources(count, seed):
    splits = {}
    for layout_index in range(5):
        indexes = list(range(layout_index, count, 5))
        # The first 20 sources are development/pilot examples, never held out.
        development = [index for index in indexes if index < 20]
        remaining = [index for index in indexes if index >= 20]
        random.Random(seed + layout_index).shuffle(remaining)
        indexes = development + remaining
        train_end, validation_end = max(len(development), int(len(indexes) * .7)), max(len(development), int(len(indexes) * .85))
        for position, index in enumerate(indexes):
            splits[index] = "train" if position < train_end else "validation" if position < validation_end else "test"
    return splits


def generate(output=DEFAULT_DATASET, count=300, seed=2026):
    output = Path(output)
    config = {"generator": GENERATOR_VERSION, "count": count, "seed": seed, "layouts": LAYOUTS}
    marker = output / "generator.json"
    if marker.exists() and json.loads(marker.read_text(encoding="utf-8")) != config:
        raise ValueError("Output belongs to a different generator run; choose a new directory.")
    if output.exists() and any(output.iterdir()) and not marker.exists():
        raise ValueError("Refusing to overwrite a directory without this generator's marker.")
    if count < 10:
        raise ValueError("At least 10 sources are needed to cover five layouts.")
    for directory in [output, output / "documents", output / "ground_truth"]:
        directory.mkdir(parents=True, exist_ok=True)
    write_json(marker, config)
    splits, documents = split_sources(count, seed), []
    for index in range(count):
        invoice = content(index, seed)
        source_id = invoice["source_id"]
        write_json(output / "ground_truth" / f"{source_id}.json", invoice)
        pdf = output / "documents" / f"{source_id}.pdf"
        render_pdf(pdf, invoice)
        # A4 at 144 dpi is sufficient for the clean OCR baseline, unlike direct PDF text.
        images = document_images(pdf, "application/pdf")
        try:
            with next(images) as raster:
                image = raster.resize((1190, 1684))
        finally:
            images.close()
        clean = output / "documents" / f"{source_id}-clean.png"
        image.save(clean, optimize=False)
        damaged, parameters = degrade(image, invoice["degradation"], seed * 100000 + index)
        scan = output / "documents" / f"{source_id}-{invoice['degradation']}.png"
        damaged.save(scan, optimize=False)
        image.close()
        damaged.close()
        for path, variant, settings in [(pdf, "pdf_text", {}), (clean, "clean", {}), (scan, invoice["degradation"], parameters)]:
            documents.append({"source_id": source_id, "layout": invoice["layout"], "split": splits[index],
                "variant": variant, "path": path.relative_to(output).as_posix(), "parameters": settings,
                "sha256": hashlib.sha256(path.read_bytes()).hexdigest()})
        if (index + 1) % 25 == 0:
            print(f"Generated {index + 1}/{count} sources", flush=True)
    manifest = {**config, "documents": documents}
    write_json(output / "manifest.json", manifest)
    print(f"Generated {count} invoices, {len(documents)} documents across five layouts in {output}", flush=True)
    return manifest


def main():
    parser = argparse.ArgumentParser(description="Generate original fictitious invoices and scan variants")
    parser.add_argument("--output", type=Path, default=DEFAULT_DATASET)
    parser.add_argument("--count", type=int, default=300)
    parser.add_argument("--seed", type=int, default=2026)
    args = parser.parse_args()
    generate(args.output, args.count, args.seed)


if __name__ == "__main__":
    main()
