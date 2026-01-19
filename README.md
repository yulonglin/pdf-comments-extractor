# PDF Comments to Markdown Extractor

A Python tool to extract comments and annotations from PDF files and export them to well-formatted Markdown documents with threading support and highlighted text.

## Features

- **Extract all comment types**: Highlights, text annotations, sticky notes
- **Thread detection**: Automatically groups replies with their parent comments
- **Highlighted text extraction**: Shows the exact text that was highlighted
- **Clean formatting**: Produces readable Markdown with proper spacing
- **Table of contents**: Easy navigation through all comments
- **Page references**: Every comment includes its page number

## Installation

### Requirements

- Python 3.7+
- PyPDF2
- pdfplumber

### Install dependencies

```bash
pip install PyPDF2 pdfplumber
```

## Usage

### Basic usage

Extract comments from a PDF:

```bash
python extract_comments.py paper.pdf
```

This creates `paper.comments.md` in the same directory.

### Specify output file

```bash
python extract_comments.py paper.pdf -o my_comments.md
```

### Specify output directory

```bash
python extract_comments.py paper.pdf --output-dir ./output/
```

### Command-line options

```
usage: extract_comments.py [-h] [-o OUTPUT] [--output-dir OUTPUT_DIR] pdf_path

positional arguments:
  pdf_path              Path to the PDF file

optional arguments:
  -h, --help            show this help message and exit
  -o OUTPUT, --output OUTPUT
                        Output markdown file path (default: PDF_NAME.comments.md)
  --output-dir OUTPUT_DIR
                        Output directory for the markdown file
```

## Output Format

The generated Markdown includes:

1. **Header**: Summary of total comments and threads
2. **Table of Contents**: Links to all comment threads
3. **Threaded conversations**: Comments organized by reply relationships
4. **Highlighted text**: Quoted text that was highlighted (when available)
5. **Comment content**: Full text of each comment

### Example output structure

```markdown
# PDF Comments - paper.pdf

**Total comments:** 103
**Conversation threads:** 31
**Standalone comments:** 35

---

## Table of Contents

### Multi-Comment Threads

1. [Thread 1](#thread-1) - Page 2: "I think this could be clearer..." (2 comments)
...

---

## Thread 1

**2 comments in conversation**

### Comment (Page 2, Highlight)

**Highlighted text:**

> the model's performance on benchmark tasks

**Comment:**

I think this could be clearer. What specific benchmarks?

  ### ↳ Reply (Page 2, Text)

  **Comment:**

  Good point - will add MMLU, GPQA, and MATH.

---
```

## How It Works

1. **Annotation extraction**: Uses PyPDF2 to extract all PDF annotations
2. **Threading**: Resolves reply-to references to build conversation threads
3. **Text extraction**: Uses pdfplumber's character-level extraction for accurate highlighted text
4. **Markdown generation**: Formats everything into readable Markdown with proper indentation

## Limitations

- Only extracts text-based annotations (no drawings or stamps)
- Highlighted text extraction may fail for complex layouts or rotated text
- Threading detection depends on PDF metadata (some PDFs may not include reply-to information)

## Troubleshooting

### "No comments found"

Your PDF may not contain any annotations, or they may be in a format not supported by PyPDF2.

### Highlighted text is missing

Some PDF viewers create highlights without proper coordinate information. The comment content will still be extracted.

### Text has spacing issues

Complex PDF layouts (multi-column, tables, etc.) may cause text extraction issues. The character-level extraction works best for single-column text.

## License

MIT License - feel free to use and modify as needed.

## Contributing

Found a bug or have a feature request? Please open an issue or submit a pull request!

## Credits

Built with:
- [PyPDF2](https://github.com/py-pdf/pypdf2) - PDF parsing
- [pdfplumber](https://github.com/jsvine/pdfplumber) - Text extraction
