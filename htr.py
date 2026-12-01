#!/usr/bin/env python3
"""Recognize text in existing Kraken/PageXML segmentations.

Expected layout:
    Handrit/manuscript_A/page001.jpg
    Handrit/manuscript_A/Segmentations/page001.xml

Output:
    Handrit/manuscript_A/HTR/page001.xml

This script uses Kraken's direct recognition API and deliberately does not use
multiprocessing. Legacy models are loaded with ``load_any``; Kraken task-model
files such as ``.safetensors`` are loaded with ``RecognitionTaskModel`` and
then passed through its underlying recognizer.

Install: pip install -U kraken tqdm
"""

from __future__ import annotations

import argparse
from concurrent.futures import ThreadPoolExecutor, as_completed
import sys
import threading
import time
import traceback
from pathlib import Path
from xml.etree import ElementTree

DEFAULT_SEGMENTATIONS = "Segmentations"
DEFAULT_OUTPUT = "HTR"
_thread_state = threading.local()


def same_name(path: Path, name: str) -> bool:
    return path.name.casefold() == name.casefold()


def image_name(xml_path: Path) -> str:
    root = ElementTree.parse(xml_path).getroot()
    page = next((element for element in root.iter()
                 if element.tag.rsplit("}", 1)[-1] == "Page"), None)
    if page is None or not page.get("imageFilename"):
        raise ValueError(f"PageXML has no imageFilename: {xml_path}")
    return Path(page.get("imageFilename")).name


def find_image(xml_path: Path, filename: str) -> Path:
    candidates = (
        xml_path.parent / filename,
        xml_path.parent.parent / filename,
    )
    for candidate in candidates:
        if candidate.is_file():
            return candidate
    checked = ", ".join(str(path) for path in candidates)
    raise FileNotFoundError(
        f"Image {filename!r} for {xml_path} was not found. Checked: {checked}"
    )


def collect_jobs(root: Path, segmentation_name: str, output_name: str,
                 force: bool) -> tuple[list[tuple[Path, Path, Path]], int]:
    jobs = []
    skipped = 0
    directories = sorted(
        path for path in root.rglob("*")
        if path.is_dir() and same_name(path, segmentation_name)
    )
    for segmentation_dir in directories:
        output_dir = segmentation_dir.parent / output_name
        xml_paths = sorted(segmentation_dir.glob("*.xml"))
        if not xml_paths:
            continue
        for xml_path in xml_paths:
            output_path = output_dir / xml_path.name
            if not force and output_path.is_file() and output_path.stat().st_size:
                skipped += 1
                continue
            try:
                image_path = find_image(xml_path, image_name(xml_path))
            except FileNotFoundError:
                skipped += 1
                continue
            jobs.append((
                xml_path,
                image_path,
                output_path,
            ))
    return jobs, skipped


def remove_outputs(root: Path, output_name: str) -> int:
    files = [
        file_path
        for directory in root.rglob("*")
        if directory.is_dir() and same_name(directory, output_name)
        for file_path in directory.glob("*.xml")
    ]
    for file_path in files:
        file_path.unlink()
    return len(files)


def recognize_page(xml_path: Path, image_path: Path, output_path: Path,
                   recognizer, task_model=False, inference_config=None) -> str:
    from PIL import Image
    from kraken.lib.xml import XMLPage
    from kraken.serialization import serialize

    page = XMLPage(xml_path, linetype="baselines")
    source = page.to_container()
    if not source.lines:
        raise ValueError(f"No baseline lines in {xml_path}")

    with Image.open(image_path) as opened:
        image = opened.convert("RGB")
        if task_model:
            records = list(
                recognizer.predict(image, source, inference_config)
            )
        else:
            from kraken import rpred

            records = list(rpred.rpred(recognizer, image, source))
        result = source.__class__(
            type=source.type,
            imagename=image_path.name,
            text_direction=source.text_direction,
            script_detection=source.script_detection,
            lines=records,
            regions=source.regions,
            line_orders=source.line_orders,
            language=source.language,
        )
        xml = serialize(result, image_size=image.size, template="pagexml")

    output_path.parent.mkdir(parents=True, exist_ok=True)
    temporary_path = output_path.with_suffix(output_path.suffix + ".tmp")
    temporary_path.write_text(xml, encoding="utf-8")
    temporary_path.replace(output_path)
    return f"{len(records)} lines"


def load_recognizer(model_path: Path):
    """Load both legacy Kraken models and Kraken task-model files."""
    if model_path.suffix.casefold() == ".safetensors":
        from kraken.tasks import RecognitionTaskModel

        from kraken.configs import RecognitionInferenceConfig

        model = RecognitionTaskModel.load_model(str(model_path))
        # A task model extracts line images with worker processes by default.
        # Zero workers is required here because this script is intentionally
        # single-process and must also work when launched by another worker.
        config = RecognitionInferenceConfig(num_line_workers=0)
        return model, True, config

    from kraken.lib.models import load_any

    return load_any(str(model_path)), False, None


def process_job(job, model_path: Path):
    """Process one page with a model private to the current thread."""
    xml_path, image_path, output_path = job
    try:
        if not hasattr(_thread_state, "model"):
            _thread_state.model = load_recognizer(model_path)
        recognizer, task_model, inference_config = _thread_state.model
        details = recognize_page(
            xml_path, image_path, output_path, recognizer,
            task_model=task_model, inference_config=inference_config,
        )
        return str(xml_path), True, details
    except Exception:
        return str(xml_path), False, traceback.format_exc()


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Run Kraken HTR on existing PageXML segmentations."
    )
    parser.add_argument("root", nargs="?", default="Handrit")
    parser.add_argument("-m", "--model", required=True,
                        help="Kraken recognition model, normally an .mlmodel")
    parser.add_argument("-s", "--segmentations", default=DEFAULT_SEGMENTATIONS,
                        help=f"segmentation folder name (default: {DEFAULT_SEGMENTATIONS})")
    parser.add_argument("-o", "--output", default=DEFAULT_OUTPUT,
                        help=f"output folder name (default: {DEFAULT_OUTPUT})")
    parser.add_argument("-f", "--force", action="store_true",
                        help="replace existing HTR XML files")
    parser.add_argument("-w", "--workers", type=int, default=1,
                        help="number of model threads (default: 1)")
    parser.add_argument("--limit", type=int, default=0,
                        help="process only the first N pages")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    try:
        from tqdm import tqdm
    except ImportError:
        print("Missing dependency: tqdm. Install it with: pip install tqdm",
              file=sys.stderr)
        return 2

    root = Path(args.root).resolve()
    model_path = Path(args.model).expanduser().resolve()

    if not root.is_dir():
        print(f"Folder not found: {root}", file=sys.stderr)
        return 2
    if not model_path.is_file():
        print(f"Model not found: {model_path}", file=sys.stderr)
        return 2
    if same_name(Path(args.output), args.segmentations):
        print("--output must be different from --segmentations", file=sys.stderr)
        return 2
    if args.limit < 0:
        print("--limit must not be negative", file=sys.stderr)
        return 2
    if args.workers < 1:
        print("--workers must be at least 1", file=sys.stderr)
        return 2

    if args.force:
        print(f"Removed {remove_outputs(root, args.output)} existing output files.")

    try:
        jobs, skipped = collect_jobs(
            root, args.segmentations, args.output, force=args.force
        )
    except Exception as error:
        print(f"Could not inspect input files: {error}", file=sys.stderr)
        return 1

    if args.limit:
        jobs = jobs[:args.limit]
    remaining = len(jobs)
    print(f"{remaining} pages remaining, {skipped} already complete.")
    if not remaining:
        return 0

    failures = []
    started = time.time()
    progress = tqdm(total=remaining, desc=f"HTR ({remaining} remaining)",
                    unit="page", dynamic_ncols=True)

    def record_result(number, result):
        path, success, message = result
        if not success:
            failures.append(path)
            tqdm.write(f"[{number}/{remaining}] FAIL {path}", file=sys.stderr)
            tqdm.write(message, file=sys.stderr)
        progress.update(1)
        progress.set_postfix(ok=number - len(failures), fail=len(failures))

    if args.workers == 1:
        try:
            model = load_recognizer(model_path)
        except Exception:
            print(f"Could not load recognition model: {model_path}",
                  file=sys.stderr)
            traceback.print_exc()
            return 1
        def run_single():
            for xml_path, image_path, output_path in jobs:
                try:
                    details = recognize_page(
                        xml_path, image_path, output_path, model[0],
                        task_model=model[1], inference_config=model[2],
                    )
                    yield str(xml_path), True, details
                except Exception:
                    yield str(xml_path), False, traceback.format_exc()

        results = run_single()
        for number, result in enumerate(results, 1):
            record_result(number, result)
    else:
        with ThreadPoolExecutor(max_workers=args.workers) as executor:
            futures = [
                executor.submit(process_job, job, model_path)
                for job in jobs
            ]
            for number, future in enumerate(as_completed(futures), 1):
                record_result(number, future.result())
    progress.close()

    print(
        f"Done in {(time.time() - started) / 60:.1f} minutes: "
        f"{len(jobs) - len(failures)} ok, {len(failures)} failed."
    )
    if failures:
        failure_file = Path("htr_failed.txt")
        failure_file.write_text("\n".join(failures), encoding="utf-8")
        print(f"Failed files listed in {failure_file}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
