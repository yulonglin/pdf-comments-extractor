#!/usr/bin/env python3
"""
Example usage of the PDF Comments Extractor
"""

from pathlib import Path
from extract_comments import CommentExtractor


def example_basic():
    """Basic usage: extract comments from a PDF"""
    print("Example 1: Basic extraction")
    print("-" * 40)
    
    extractor = CommentExtractor("paper.pdf")
    output_path = extractor.run()
    
    print(f"Comments exported to: {output_path}\n")


def example_custom_output():
    """Extract with custom output path"""
    print("Example 2: Custom output path")
    print("-" * 40)
    
    extractor = CommentExtractor("paper.pdf")
    output_path = extractor.run(output_path="my_comments.md")
    
    print(f"Comments exported to: {output_path}\n")


def example_inspect_data():
    """Inspect extracted data programmatically"""
    print("Example 3: Inspect comment data")
    print("-" * 40)
    
    extractor = CommentExtractor("paper.pdf")
    
    # Run extraction steps
    extractor.extract_annotations()
    extractor.extract_highlighted_text()
    extractor.build_threads()
    
    # Print statistics
    print(f"Total comments: {len(extractor.comments)}")
    print(f"Total threads: {len(extractor.threads)}")
    
    # Count by type
    types = {}
    for comment in extractor.comments:
        types[comment['type']] = types.get(comment['type'], 0) + 1
    
    print("\nComments by type:")
    for ctype, count in types.items():
        print(f"  {ctype}: {count}")
    
    # Show conversation threads
    conversations = [t for t in extractor.threads if len(t) > 1]
    print(f"\nConversation threads: {len(conversations)}")
    
    if conversations:
        print("\nFirst conversation thread:")
        thread = conversations[0]
        for i, comment in enumerate(thread):
            indent = "  " * i
            preview = comment['content'][:50].replace('\n', ' ')
            print(f"{indent}[Page {comment['page']}] {preview}...")
    
    print()


def example_filter_by_page():
    """Filter comments by page range"""
    print("Example 4: Filter by page")
    print("-" * 40)
    
    extractor = CommentExtractor("paper.pdf")
    extractor.extract_annotations()
    
    # Filter to pages 1-5
    page_range = (1, 5)
    filtered = [c for c in extractor.comments if page_range[0] <= c['page'] <= page_range[1]]
    
    print(f"Comments on pages {page_range[0]}-{page_range[1]}: {len(filtered)}")
    print()


def example_batch_process():
    """Process multiple PDFs"""
    print("Example 5: Batch processing")
    print("-" * 40)
    
    pdf_files = Path(".").glob("*.pdf")
    output_dir = Path("./comments_output")
    output_dir.mkdir(exist_ok=True)
    
    for pdf_path in pdf_files:
        print(f"Processing: {pdf_path.name}")
        try:
            extractor = CommentExtractor(pdf_path)
            output = output_dir / f"{pdf_path.stem}.comments.md"
            extractor.run(output_path=str(output))
            print(f"  ✓ Saved to: {output}")
        except Exception as e:
            print(f"  ✗ Error: {e}")
    
    print()


if __name__ == '__main__':
    print("PDF Comments Extractor - Usage Examples")
    print("=" * 40)
    print()
    
    # Run examples (comment out the ones you don't want to run)
    # example_basic()
    # example_custom_output()
    # example_inspect_data()
    # example_filter_by_page()
    # example_batch_process()
    
    print("Note: Uncomment the examples you want to run in this file")
