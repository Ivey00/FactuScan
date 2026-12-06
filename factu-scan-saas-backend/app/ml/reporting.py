def markdown_report(report):
    lines = ["# FactuScan synthetic held-out evaluation", "", f"Generated: {report['evaluated_at']}", "",
        "These results measure this generated dataset, not arbitrary real supplier invoices.",
        "Train, calibration and test source invoices are disjoint; augmented variants stay together.",
        "The first 20 pilot sources are reserved for training. Test labels are not used for fitting.", "",
        f"Sources: {report['source_counts']}. Documents: {report['document_counts']}.",
        f"Test documents: {report['extraction']['documents']}. All-eight-field exact accuracy: {report['extraction']['all_fields_accuracy']:.2%}.", "",
        "## Field extraction (values are unchanged by the ML confidence check)", "",
        "| Field | Correct | Missing | Accuracy |", "|---|---:|---:|---:|"]
    for field, stats in report["extraction"]["fields"].items():
        lines.append(f"| {field} | {stats['correct']}/{stats['total']} | {stats['missing']} | {stats['accuracy']:.2%} |")
    lines += ["", "## Confidence on detected, directly extracted fields", "",
        "| Scores | Brier (lower is better) | ECE | Accepted ≥80% | Wrong accepted | Accepted precision |",
        "|---|---:|---:|---:|---:|---:|"]
    for name, stats in report["confidence"].items():
        precision = f"{stats['accepted_precision']:.2%}" if stats["accepted_precision"] is not None else "n/a"
        lines.append(f"| {name} | {stats['brier']:.4f} | {stats['ece_10_bins']:.4f} | {stats['accepted']} | {stats['wrong_high_confidence']} | {precision} |")
    lines += ["", "The deployed policy caps heuristic scores with the learned probability; it never raises scores.",
        "Inferred totals keep their explicit inferred source and mandatory human review.", "",
        "## Input variants", "", "| Variant | Documents | All fields correct |", "|---|---:|---:|"]
    for variant, stats in report["by_variant"].items():
        lines.append(f"| {variant} | {stats['documents']} | {stats['all_fields_accuracy']:.2%} |")
    lines += ["", "## Layouts", "", "| Layout | Documents | All fields correct |", "|---|---:|---:|"]
    for layout, stats in report["by_layout"].items():
        lines.append(f"| {layout} | {stats['documents']} | {stats['all_fields_accuracy']:.2%} |")
    lines += ["", "## Numerical errors and review routing", "",
        f"Numeric errors by currency (detected amounts only; no FX conversion): `{report['extraction']['numeric_error_by_currency']}`", "",
        f"Automatic anomaly/low-confidence review rate: `{report['review_routing']}`.",
        "Missing fields, arithmetic/rate inconsistencies and all human-confirmation requirements still apply.",
        "A high model probability never marks an invoice validated.", "",
        "No document-level bootstrap confidence interval or independent real-invoice generalization is claimed.",
        "See evaluation.json for bin counts, checksums, per-field/variant/layout details and model metadata.", ""]
    return "\n".join(lines)
