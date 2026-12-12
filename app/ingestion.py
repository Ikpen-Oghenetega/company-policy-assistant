
from pathlib import Path
import re


# Locate the policies directory relative to the project root
PROJECT_ROOT = Path(__file__).resolve().parent.parent
POLICIES_DIR = PROJECT_ROOT / "policies"

# Maximum chunk size in characters
MAX_CHUNK_SIZE = 1200


def load_markdown_files():
    """
    Load all Markdown policy documents from the policies folder.
    """

    documents = []

    policy_files = sorted(POLICIES_DIR.glob("*.md"))

    if not policy_files:
        raise FileNotFoundError(
            f"No Markdown files found in {POLICIES_DIR}"
        )

    for file_path in policy_files:
        content = file_path.read_text(encoding="utf-8")

        documents.append({
            "doc_id": file_path.stem,
            "file_name": file_path.name,
            "content": content
        })

    return documents


def split_long_section(text, max_size=MAX_CHUNK_SIZE):
    """
    Split long sections into smaller chunks without
    unnecessarily breaking paragraphs.
    """

    paragraphs = [
        paragraph.strip()
        for paragraph in re.split(r"\n\s*\n", text)
        if paragraph.strip()
    ]

    chunks = []
    current_chunk = ""

    for paragraph in paragraphs:

        # Handle an unusually long individual paragraph
        if len(paragraph) > max_size:

            if current_chunk:
                chunks.append(current_chunk)
                current_chunk = ""

            for start in range(0, len(paragraph), max_size):
                chunks.append(
                    paragraph[start:start + max_size]
                )

            continue

        candidate = (
            current_chunk + "\n\n" + paragraph
            if current_chunk else paragraph
        )

        if len(candidate) <= max_size:
            current_chunk = candidate

        else:
            chunks.append(current_chunk)
            current_chunk = paragraph

    if current_chunk:
        chunks.append(current_chunk)

    return chunks


def chunk_document(document):
    """
    Divide a policy document into section-aware chunks.

    Each chunk retains its document ID, section number
    and section heading for accurate citations.
    """

    chunks = []

    lines = document["content"].splitlines()

    section_pattern = re.compile(
        r"^##\s+(\d+)\.\s+(.+)$"
    )

    current_section = None
    current_heading = None
    section_lines = []

    def save_section():
        if current_section is None:
            return

        section_text = "\n".join(section_lines).strip()

        if not section_text:
            return

        text_parts = split_long_section(section_text)

        for part_number, part in enumerate(text_parts, start=1):

            chunks.append({
                "doc_id": document["doc_id"],
                "section": current_section,
                "heading": current_heading,
                "part": part_number,
                "text": part,
                "embedding_text": (
                    f"Policy: {document['doc_id']}\n"
                    f"Section: {current_section}\n"
                    f"Heading: {current_heading}\n\n"
                    f"{part}"
                )
            })

    for line in lines:

        match = section_pattern.match(line)

        if match:
            save_section()

            current_section = match.group(1)
            current_heading = match.group(2)
            section_lines = []

        elif current_section is not None:
            # Stop at the next top-level Markdown heading
            if line.startswith("# "):
                save_section()
                current_section = None
                current_heading = None
                section_lines = []
            else:
                section_lines.append(line)

    save_section()

    return chunks


def ingest_policies():
    """
    Load all policies and convert them into chunks.
    """

    documents = load_markdown_files()

    all_chunks = []

    for document in documents:
        document_chunks = chunk_document(document)
        all_chunks.extend(document_chunks)

        print(
            f"{document['file_name']}: "
            f"{len(document_chunks)} chunks"
        )

    return all_chunks


if __name__ == "__main__":

    chunks = ingest_policies()

    print("\nINGESTION SUMMARY")
    print("-----------------")
    print(f"Documents loaded: {len(load_markdown_files())}")
    print(f"Total chunks: {len(chunks)}")

    print("\nFIRST CHUNK PREVIEW")
    print("-------------------")

    if chunks:
        print(chunks[0])
