"""Choose the release tag and synchronize Manager/native version metadata."""
import argparse
import os
from pathlib import Path
import re
import sys
import tempfile


def version_tuple(value):
    match = re.fullmatch(r"v?(\d+)\.(\d+)\.(\d+)", value.strip())
    if not match:
        raise ValueError(f"Invalid release version: {value!r}")
    version = tuple(int(part) for part in match.groups())
    if any(part > 65535 for part in version):
        raise ValueError("Version components must fit Windows version metadata")
    return version


def replace_one(source, pattern, replacement):
    updated, count = re.subn(pattern, lambda _: replacement, source, flags=re.MULTILINE)
    if count != 1:
        raise ValueError(f"Expected one version field: {pattern}")
    return updated


def prepare(root, requested=None):
    root = Path(root)
    project_path = root / "Manager/SecondaryMotion.Manager.csproj"
    native_path = root / "src/version.rc"
    project = project_path.read_bytes().decode("utf-8")
    native = native_path.read_bytes().decode("utf-8")
    match = re.search(r"<Version>([^<]+)</Version>", project)
    if not match:
        raise ValueError("Manager Version field missing")
    current = version_tuple(match.group(1))
    last_path = root / "dist/last_version.txt"
    if requested:
        chosen = version_tuple(requested)
    elif last_path.exists():
        last = version_tuple(last_path.read_text(encoding="utf-8-sig"))
        # A pre-bumped project version is also the retry version after a
        # failed build/package. Advance only after a successful package.
        chosen = current if current > last else (last[0], last[1], last[2] + 1)
    else:
        chosen = current
    number = ".".join(map(str, chosen))
    version_tuple(number)
    new_project = project
    for field, value in (("Version", number), ("AssemblyVersion", number + ".0"),
                         ("FileVersion", number + ".0")):
        new_project = replace_one(new_project, rf"<{field}>[^<]+</{field}>", f"<{field}>{value}</{field}>")
    new_native = native
    for field, value in zip(("MAJOR", "MINOR", "PATCH"), chosen):
        new_native = replace_one(new_native, rf"^#define SM_VERSION_{field} \d+", f"#define SM_VERSION_{field} {value}")
    new_native = replace_one(new_native, r'"Endfield Secondary Motion Tool v\d+\.\d+\.\d+"',
                             f'"Endfield Secondary Motion Tool v{number}"')
    # Validate both complete rewrites before changing either source file.
    for path, old, new in ((project_path, project, new_project), (native_path, native, new_native)):
        if old == new:
            continue
        descriptor, filename = tempfile.mkstemp(dir=path.parent, prefix=path.name, suffix=".tmp")
        temporary = Path(filename)
        try:
            with os.fdopen(descriptor, "wb") as stream:
                stream.write(new.encode("utf-8"))
            os.replace(temporary, path)
        finally:
            temporary.unlink(missing_ok=True)
    return "v" + number


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("version", nargs="?")
    args = parser.parse_args()
    try:
        print(prepare(Path(__file__).resolve().parents[1], args.version))
    except (OSError, ValueError) as error:
        print(f"[ERROR] Release version preparation failed: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
