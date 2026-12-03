"""Regenerate the graph universes; count and hash every graph6 record.

This checks the sizes of the input universes, NOT the claimed GHZ rejection
classification. nauty is a separate prerequisite. Output is deterministic for
a fixed nauty build. With --save-streams, gzip stores every graph (mtime=0).
"""
import argparse
import gzip
import hashlib
import json
import shutil
import subprocess
import time
from pathlib import Path


def stream_census(executable, max_degree, destination=None):
    command = [executable, "-c", "-d2", f"-D{max_degree}", "10"]
    start = time.monotonic()
    process = subprocess.Popen(command, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    digest, count = hashlib.sha256(), 0
    archive = gzip.GzipFile(filename=str(destination), mode="wb", mtime=0) if destination else None
    try:
        for record in process.stdout:
            if not record.startswith(b"I") or len(record.rstrip(b"\n")) != 9:
                raise RuntimeError("Unexpected graph6 record in ten-vertex census")
            count += 1
            digest.update(record)
            if archive:
                archive.write(record)
    finally:
        if archive:
            archive.close()
    stderr = process.stderr.read().decode()
    if process.wait() != 0:
        raise RuntimeError(stderr)
    return {"command": command, "count": count, "stream_sha256": digest.hexdigest(),
            "elapsed_seconds": round(time.monotonic() - start, 3), "stderr": stderr,
            "archive": destination.name if destination else None}


def run(save_directory=None):
    executable = shutil.which("geng") or shutil.which("nauty-geng")
    if not executable:
        return {"checks": [{"id": "census.geng_available", "status": "unverified",
                            "details": "Install nauty (geng or nauty-geng) to reproduce graph universe counts."}]}
    if save_directory:
        save_directory.mkdir(parents=True, exist_ok=True)
    streams = {}
    for degree in [6, 7]:
        output = save_directory / f"connected_n10_d2_D{degree}.g6.gz" if save_directory else None
        streams[str(degree)] = stream_census(executable, degree, output)
    count6, count7 = streams["6"]["count"], streams["7"]["count"]
    checks = [
        {"id": "census.degree_at_most_6", "status": "pass" if count6 == 3808699 else "fail",
         "details": {"observed": count6, "claimed": 3808699}},
        {"id": "census.degree_exactly_7", "status": "pass" if count7 - count6 == 3974406 else "fail",
         "details": {"observed": count7 - count6, "claimed": 3974406}},
    ]
    return {"checks": checks, "streams": streams,
            "executable_sha256": hashlib.sha256(Path(executable).read_bytes()).hexdigest(),
            "limitation": "No GHZ feasibility or completeness conclusion follows from these counts alone."}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--save-streams", type=Path)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    result = run(args.save_streams)
    rendered = json.dumps(result, indent=2) + "\n"
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(rendered)
    else:
        print(rendered, end="")
    raise SystemExit(1 if any(c["status"] == "fail" for c in result["checks"]) else 0)
