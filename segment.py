#!/usr/bin/env python3
"""
Batch baseline/layout segmentation of manuscript images with kraken 7.x (CPU only).

Expected layout:
    Handrit/
        manuscript_A/  page001.jpg page002.jpg ...
        manuscript_B/  ...

Output (next to each image, or in OUT_DIR if set):
    page001.xml   -> PageXML with regions, baselines, polygons, reading order
Resumable: images with an existing output are skipped.

Install:  pip install -U kraken      (Python 3.10-3.13)
Usage:    python segment_handrit.py Handrit [-o out_dir] [-m model.safetensors] [-w 4]
"""
import argparse
import logging
import os
import sys
import time
import traceback
from multiprocessing import get_context
from pathlib import Path

IMG_EXTS = {".jpg", ".jpeg", ".png", ".tif", ".tiff", ".bmp", ".webp"}
SEG_DIRNAME = "segmentations"

# per-process state (set in worker_init)
_model = None
_config = None


def worker_init(model_path):
    """Runs once per worker: limit threads, load model on CPU."""
    global _model, _config
    os.environ["OMP_NUM_THREADS"] = "1"
    os.environ["MKL_NUM_THREADS"] = "1"

    import torch
    torch.set_num_threads(1)

    from kraken.tasks import SegmentationTaskModel
    from kraken.configs import SegmentationInferenceConfig

    _model = SegmentationTaskModel.load_model(model_path) if model_path \
        else SegmentationTaskModel.load_model()

    # Force CPU / full precision; fall back to defaults if the field names differ
    try:
        _config = SegmentationInferenceConfig(accelerator="cpu", precision="32-true")
    except TypeError:
        try:
            _config = SegmentationInferenceConfig(device="cpu", precision="32-true")
        except TypeError:
            _config = SegmentationInferenceConfig()


def process(job):
    img_path, out_path = job
    try:
        import dataclasses
        from PIL import Image
        from kraken.serialization import serialize

        t0 = time.time()
        with Image.open(img_path) as im:
            im = im.convert("RGB")
            seg = _model.predict(im, _config)

            # predict() only sees a PIL image, so set the filename explicitly
            try:
                seg = dataclasses.replace(seg, imagename=img_path.name)
            except TypeError:                       # not a dataclass in this version
                seg.imagename = img_path.name

            xml = serialize(seg, image_size=im.size, template="pagexml")

        out_path.parent.mkdir(parents=True, exist_ok=True)
        tmp = out_path.with_suffix(".tmp")
        tmp.write_text(xml, encoding="utf-8")
        tmp.replace(out_path)
        return (str(img_path), True, f"{len(seg.lines)} lines, {time.time()-t0:.1f}s")
    except Exception:
        return (str(img_path), False, traceback.format_exc(limit=3))


def collect_jobs(root: Path, out_root=None):
    """Output goes to <image's folder>/segmentations/<name>.xml"""
    jobs, skipped = [], 0
    for img in sorted(p for p in root.rglob("*") if p.suffix.lower() in IMG_EXTS):
        if SEG_DIRNAME in img.parent.parts[len(root.parts):]:
            continue                      # ignore anything already inside a segmentations folder
        out = img.parent / SEG_DIRNAME / (img.stem + ".xml")
        if out.exists() and out.stat().st_size > 0:
            skipped += 1
            continue
        jobs.append((img, out))
    return jobs, skipped


def delete_existing(root: Path, assume_yes: bool = False) -> int:
    """Delete *.xml inside every <root>/**/segmentations/ folder; remove folder if empty."""
    seg_dirs = [d for d in root.rglob(SEG_DIRNAME) if d.is_dir()]
    files = [f for d in seg_dirs for f in d.glob("*.xml")]
    if not files:
        return 0
    if not assume_yes:
        ans = input(f"Delete {len(files)} existing segmentation files under {root}? [y/N] ")
        if ans.strip().lower() != "y":
            sys.exit("Aborted.")
    for f in files:
        f.unlink()
    for d in seg_dirs:
        try:
            d.rmdir()                 # only succeeds if empty
        except OSError:
            pass
    return len(files)


def main():
    from tqdm import tqdm

    ap = argparse.ArgumentParser()
    ap.add_argument("root", nargs="?", default="Handrit")
    ap.add_argument("-m", "--model", default=None, help="segmentation model (.safetensors)")
    ap.add_argument("-w", "--workers", type=int, default=4)
    ap.add_argument("-f", "--force", action="store_true",
                    help="delete existing segmentations and redo everything")
    ap.add_argument("-y", "--yes", action="store_true",
                    help="don't ask for confirmation when using --force")
    args = ap.parse_args()

    root = Path(args.root)
    if not root.is_dir():
        sys.exit(f"Folder not found: {root}")

    if Path(args.model).is_file():
        print(f"Using model: {args.model}")
    else:
        print("Using default kraken segmentation model.")

    logging.basicConfig(level=logging.WARNING)

    if args.force:
        n = delete_existing(root, args.yes)
        print(f"Deleted {n} existing segmentation files.")

    jobs, skipped = collect_jobs(root)
    print(f"{len(jobs)} images to process, {skipped} already done.")
    if not jobs:
        return

    ok = fail = 0
    failed = []
    t0 = time.time()
    with get_context("spawn").Pool(args.workers, initializer=worker_init,
                                   initargs=(args.model,)) as pool:
        bar = tqdm(pool.imap_unordered(process, jobs), total=len(jobs),
                   unit="img", dynamic_ncols=True)
        for path, success, msg in bar:
            if success:
                ok += 1
            else:
                fail += 1
                failed.append(path)
                tqdm.write(f"FAIL {path}\n{msg}", file=sys.stderr)
            bar.set_postfix(ok=ok, fail=fail, last=Path(path).name[:25])

    print(f"\nDone in {(time.time()-t0)/60:.1f} min: {ok} ok, {fail} failed.")
    if failed:
        Path("segment_failed.txt").write_text("\n".join(failed), encoding="utf-8")
        print("Failed files listed in segment_failed.txt (re-run to retry).")


if __name__ == "__main__":
    main()