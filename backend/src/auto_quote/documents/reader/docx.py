from io import BytesIO

from docx import Document
from docx.table import Table
from docx.text.paragraph import Paragraph

from auto_quote.documents.reader.document_reader import DocumentReader


class DOCXDocumentReader(DocumentReader):
    """
    Reads the paragraphs and tables of the body in the order they appear, so a table stays under the heading that introduces it. A table
    row becomes one line with " | " between the cells.
    """

    def read_text(self, content: bytes) -> str:
        document = Document(BytesIO(content))
        lines: list[str] = []
        for block in document.iter_inner_content():
            if isinstance(block, Paragraph):
                lines.append(block.text)
            elif isinstance(block, Table):
                lines.extend(_format_table_rows(block))
        return "\n".join(lines).strip()


def _format_table_rows(table: Table) -> list[str]:
    rows = []
    for row in table.rows:
        # A merged cell is returned once for every grid column it spans; it is written once.
        cells = []
        for cell in row.cells:
            if not cells or cell._tc is not cells[-1]._tc:
                cells.append(cell)
        rows.append(" | ".join(cell.text for cell in cells))
    return rows
