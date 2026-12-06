"""Reproducible academic pipeline; production never trains from tenant uploads."""
import argparse
from pathlib import Path

from app.ml.collect import collect
from app.ml.dataset.generate import DEFAULT_DATASET, generate
from app.ml.evaluate import evaluate
from app.ml.train import DEFAULT_MODEL, train


def main():
    parser = argparse.ArgumentParser(description="Generate 300+ invoices, observe real OCR, train and evaluate")
    parser.add_argument("--dataset", type=Path, default=DEFAULT_DATASET)
    parser.add_argument("--model", type=Path, default=DEFAULT_MODEL)
    parser.add_argument("--count", type=int, default=300)
    parser.add_argument("--seed", type=int, default=2026)
    parser.add_argument("--workers", type=int, choices=range(1, 9), default=4)
    args = parser.parse_args()
    if args.count < 300:
        parser.error("Academic runs require at least 300 source invoices.")
    generate(args.dataset, args.count, args.seed)
    collect(args.dataset, args.workers)
    train(args.dataset, args.model, args.seed)
    evaluate(args.dataset, args.model)


if __name__ == "__main__":
    main()
