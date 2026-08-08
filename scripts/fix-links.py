#!/usr/bin/env python3

from pathlib import Path
from urllib.parse import urlsplit, urlunsplit
import posixpath
import re


URL_ATTR_RE = re.compile(
    r'(?P<prefix>\b(?:href|src)\s*=\s*)'
    r'(?P<quote>["\'])'
    r'(?P<url>.*?)'
    r'(?P=quote)',
    re.IGNORECASE,
)


SKIP_SCHEMES = {
    "http",
    "https",
    "ftp",
    "mailto",
    "tel",
    "javascript",
    "data",
    "blob",
}


def should_skip(url: str) -> bool:
    """Return True for URLs that should not be processed."""

    if not url:
        return True

    # Fragment-only URL.
    if url.startswith("#"):
        return True

    # Protocol-relative URL.
    if url.startswith("//"):
        return True

    parsed = urlsplit(url)

    # External/special URL.
    if parsed.scheme.lower() in SKIP_SCHEMES:
        return True

    return False


def target_candidates(path: str):
    """
    Return possible project-relative filesystem paths.

    Examples:

        /foo/bar
            -> foo/bar
            -> foo/bar.html
            -> foo/bar/index.html

        /foo/bar.html
            -> foo/bar.html

        /
            -> index.html
    """

    path = path.lstrip("/")

    # Root URL "/" maps to the project's index.html.
    if not path:
        return ["index.html"]

    # Already explicitly points to an HTML file.
    if path.lower().endswith(".html"):
        return [path]

    return [
        path,
        path + ".html",
        path.rstrip("/") + "/index.html",
    ]


def find_existing_target(url_path: str, root: Path):
    """
    Find the first existing target for a URL path.

    Returns the project-relative POSIX path, or None.
    """

    for candidate in target_candidates(url_path):
        filesystem_path = root / Path(candidate)

        if filesystem_path.is_file():
            return candidate

    return None


def convert_url(url: str, html_file: Path, root: Path):
    """
    Convert a root-relative URL into a relative URL.

    Returns:
        (new_url, valid)

    If no valid target can be found, the original URL
    is returned and valid=False.
    """

    if should_skip(url):
        return url, True

    parsed = urlsplit(url)

    # Only process root-relative URLs.
    if not parsed.path.startswith("/"):
        return url, True

    # Find an actual target.
    target = find_existing_target(parsed.path, root)

    # No valid target -> keep the original URL.
    if target is None:
        return url, False

    # HTML file relative to project root.
    html_relative = html_file.relative_to(root)

    # Directory containing the HTML file.
    html_dir = html_relative.parent.as_posix()

    if html_dir == ".":
        html_dir = ""

    # Calculate path relative to the HTML file's directory.
    relative_path = posixpath.relpath(
        target,
        start=html_dir or ".",
    )

    # Preserve query string and fragment.
    new_url = urlunsplit((
        "",
        "",
        relative_path,
        parsed.query,
        parsed.fragment,
    ))

    return new_url, True


def main():
    # The current working directory is the archive/site root.
    root = Path.cwd().resolve()

    broken_links_file = root / "broken-links.txt"

    print(f"Project root: {root}")
    print()

    html_files = sorted(root.rglob("*.html"))

    changed_files = 0
    changed_urls = 0

    # A set automatically deduplicates broken URLs.
    broken_links = set()

    for html_file in html_files:
        original = html_file.read_text(encoding="utf-8")

        file_changed = False

        def replace(match: re.Match) -> str:
            nonlocal file_changed
            nonlocal changed_urls

            prefix = match.group("prefix")
            quote = match.group("quote")
            url = match.group("url")

            new_url, valid = convert_url(
                url,
                html_file,
                root,
            )

            if not valid:
                broken_links.add(url)

                # Keep the broken URL unchanged.
                return match.group(0)

            if new_url != url:
                file_changed = True
                changed_urls += 1

                print(
                    f"{html_file.relative_to(root)}:"
                    f"\n    {url}"
                    f"\n -> {new_url}"
                )

            return f"{prefix}{quote}{new_url}{quote}"

        modified = URL_ATTR_RE.sub(replace, original)

        if file_changed:
            html_file.write_text(
                modified,
                encoding="utf-8",
            )
            changed_files += 1

    # Write deduplicated broken links.
    with broken_links_file.open(
        "w",
        encoding="utf-8",
    ) as f:
        for url in sorted(broken_links):
            f.write(url + "\n")

    print()
    print("=" * 60)
    print(f"HTML files processed : {len(html_files)}")
    print(f"HTML files changed   : {changed_files}")
    print(f"URLs fixed           : {changed_urls}")
    print(f"Broken URLs          : {len(broken_links)}")
    print(f"Broken links written : {broken_links_file}")
    print("=" * 60)


if __name__ == "__main__":
    main()
