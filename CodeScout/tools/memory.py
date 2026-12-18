"""Store Markdown notes in the local notes directory."""

from pathlib import Path

NOTES_DIR = Path("notes")


def _note_path(filename: str) -> Path:
    path = NOTES_DIR / filename
    if path.suffix != ".md" or path.name != filename or path.is_symlink():
        raise ValueError("Use a Markdown filename within the notes directory.")
    return path


def save_note(title: str, content: str) -> dict:
    """Save a note, replacing any previous note with the same filename."""
    try:
        path = _note_path(title.lower().replace(" ", "_") + ".md")
        NOTES_DIR.mkdir(exist_ok=True)
        path.write_text(content, encoding="utf-8")
        return {"message": "Note saved successfully.", "filename": path.name}
    except (OSError, ValueError) as exc:
        return {"error": str(exc)}


def search_notes(query: str) -> dict:
    """Search local note names and contents, ignoring case."""
    matches = []
    term = query.casefold()
    try:
        for path in sorted(NOTES_DIR.glob("*.md")):
            if path.is_symlink() or not path.is_file():
                continue
            if (
                term in path.name.casefold()
                or term in path.read_text(encoding="utf-8").casefold()
            ):
                matches.append(path.name)
        return {"notes": matches}
    except (OSError, ValueError) as exc:
        return {"error": str(exc)}


def read_note(filename: str) -> dict:
    """Read a saved Markdown note."""
    try:
        content = _note_path(filename).read_text(encoding="utf-8")
        return {"filename": filename, "content": content}
    except (OSError, ValueError) as exc:
        return {"error": str(exc)}
