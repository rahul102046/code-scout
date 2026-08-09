import os

NOTES_DIR = "notes"

# Create the notes directory if it doesn't exist
os.makedirs(NOTES_DIR, exist_ok=True)


def save_note(title: str, content: str) -> dict:
    """
    Save a note as a Markdown file.
    """

    filename = title.lower().replace(" ", "_") + ".md"
    filepath = os.path.join(NOTES_DIR, filename)

    try:
        with open(filepath, "w", encoding="utf-8") as f:
            f.write(content)

        return {
            "message": "Note saved successfully.",
            "filename": filename,
        }

    except Exception as e:
        return {"error": str(e)}


def search_notes(query: str) -> dict:
    """
    Search notes by filename or content.
    """

    try:
        matches = []

        for filename in os.listdir(NOTES_DIR):

            if not filename.endswith(".md"):
                continue

            filepath = os.path.join(NOTES_DIR, filename)

            with open(filepath, "r", encoding="utf-8") as f:
                content = f.read()

            if (
                query.lower() in filename.lower()
                or query.lower() in content.lower()
            ):
                matches.append(filename)

        return {"notes": matches}

    except Exception as e:
        return {"error": str(e)}


def read_note(filename: str) -> dict:
    """
    Read a saved note.
    """

    filepath = os.path.join(NOTES_DIR, filename)

    try:
        with open(filepath, "r", encoding="utf-8") as f:
            content = f.read()

        return {
            "filename": filename,
            "content": content,
        }

    except Exception as e:
        return {"error": str(e)}


if __name__ == "__main__":

    print("=" * 60)
    print("SAVE")
    print("=" * 60)

    print(
        save_note(
            "FlashAttention",
            "# FlashAttention\n\nFlashAttention is an IO-aware attention algorithm.",
        )
    )

    print()

    print("=" * 60)
    print("SEARCH")
    print("=" * 60)

    print(search_notes("attention"))

    print()

    print("=" * 60)
    print("READ")
    print("=" * 60)

    print(read_note("flashattention.md"))