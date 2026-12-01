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

TEST_STORE_DIR = Path("memory/scalability_timing_store")

TEST_QUERY = (
    "What employee benefits does the company provide?"
)


# --------------------------------------------------
# 2. Run retrieval experiment
# --------------------------------------------------

def main():

    ingestion = DocumentIngestion(
        persist_dir=str(TEST_STORE_DIR)
    )

    print("\n========== RETRIEVAL SCALABILITY TEST ==========")

    print(f"Query: {TEST_QUERY}")
    print(f"User: {TEST_USER}")

    # ----------------------------------------------
    # 1. Warm-up: initialize embedding model
    # ----------------------------------------------

    print("\nInitializing embedding model...")

    ingestion.search(
        query=TEST_QUERY,
        user_id=TEST_USER,
        k=5,
        include_shared=False
    )

    print("Warm-up completed.")

    # ----------------------------------------------
    # 2. Measure retrieval performance
    # ----------------------------------------------

    retrieval_times = []

    for run in range(5):

        start_time = time.perf_counter()

        results = ingestion.search(
            query=TEST_QUERY,
            user_id=TEST_USER,
            k=5,
            include_shared=False
        )

        elapsed_time = time.perf_counter() - start_time

        retrieval_times.append(elapsed_time)

        print(
            f"Run {run + 1}: "
            f"{elapsed_time:.4f} seconds"
        )

    # ----------------------------------------------
    # 3. Calculate performance statistics
    # ----------------------------------------------

    import statistics

    print("\n========== PERFORMANCE RESULTS ==========")

    print(f"Index size: 12,959 chunks")
    print(f"Results returned: {len(results)}")
    print(f"Average retrieval time: {statistics.mean(retrieval_times):.4f} seconds")
    print(f"Median retrieval time: {statistics.median(retrieval_times):.4f} seconds")
    print(f"Fastest retrieval: {min(retrieval_times):.4f} seconds")
    print(f"Slowest retrieval: {max(retrieval_times):.4f} seconds")

    # ----------------------------------------------
    # 4. Display retrieved content
    # ----------------------------------------------

    print("\n========== RETRIEVED CHUNKS ==========")

    for index, document in enumerate(results, start=1):

        print(f"\nResult #{index}")

        print(f"Content: {document.page_content[:250]}")

        print(f"Document: {document.metadata.get('document_name')}")

        print(f"Version: {document.metadata.get('document_version')}")

    print("\n========================================")

if __name__ == "__main__":

    main()