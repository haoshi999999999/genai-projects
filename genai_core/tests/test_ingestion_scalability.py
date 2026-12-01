import time
import sys
from pathlib import Path

# Add the genai_core project root to Python's import path.
PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

from memory.document_ingestion import DocumentIngestion


# --------------------------------------------------
# 1. Test configuration
# --------------------------------------------------

TEST_USER = "scalability-test@example.com"

TEST_FILE_DIR = Path("scalability_test_files")

#TEST_STORE_DIR = Path("memory/scalability_test_store")
TEST_STORE_DIR = Path("memory/scalability_timing_store")

TEST_FILE_DIR.mkdir(
    parents=True,
    exist_ok=True
)


# --------------------------------------------------
# 2. Generate a TXT file of a target size
# --------------------------------------------------

def generate_test_file(target_size):

    file_name = f"test_{target_size // 1024}KB.txt"

    file_path = TEST_FILE_DIR / file_name

    paragraphs = []

    current_size = 0

    paragraph_number = 1

    while current_size < target_size:

        paragraph = (
            f"Paragraph {paragraph_number}: "
            "The company provides employees with vacation benefits, "
            "health insurance, professional development, and flexible "
            "working arrangements. Employees should follow the official "
            "company policies when requesting benefits or submitting "
            "administrative requests.\n\n"
        )

        paragraphs.append(paragraph)

        current_size += len(
            paragraph.encode("utf-8")
        )

        paragraph_number += 1

    content = "".join(paragraphs)

    # Keep the generated file close to the requested size.
    content = content.encode("utf-8")[:target_size].decode(
        "utf-8",
        errors="ignore"
    )

    file_path.write_text(
        content,
        encoding="utf-8"
    )

    return file_path


# --------------------------------------------------
# 3. Calculate persisted FAISS storage size
# --------------------------------------------------

def get_directory_size(directory):

    if not directory.exists():

        return 0

    return sum(
        file.stat().st_size
        for file in directory.rglob("*")
        if file.is_file()
    )


# --------------------------------------------------
# 4. Run the ingestion experiment
# --------------------------------------------------

def main():

    ingestion = DocumentIngestion(
        persist_dir=str(TEST_STORE_DIR)
    )

    target_size = 10 * 1024 * 1024

    file_path = generate_test_file(
        target_size
    )

    actual_file_size = file_path.stat().st_size

    print("\n========== INGESTION TEST ==========")

    print(f"File: {file_path}")

    print(f"File size: {actual_file_size:,} bytes")

    start_time = time.perf_counter()

    result = ingestion.load(
        file_path=file_path,
        user_id=TEST_USER,
        document_name="Scalability Timing Test 10MB",
        document_version="1.0",
        authority="Informational",
        owner_department="Engineering"
    )

    elapsed_time = time.perf_counter() - start_time

    storage_size = get_directory_size(
        TEST_STORE_DIR
    )

    print("\n========== RESULTS ==========")

    print(f"Ingestion status: {result['status']}")

    print(f"Chunks created: {result['chunks']}")

    print(f"Ingestion time: {elapsed_time:.4f} seconds")

    print(f"FAISS storage size: {storage_size:,} bytes")

    print("\n===================================")


if __name__ == "__main__":

    main()