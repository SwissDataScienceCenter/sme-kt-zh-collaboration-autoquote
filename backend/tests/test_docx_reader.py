from io import BytesIO
from unittest import TestCase

from docx import Document

from auto_quote.documents.reader.docx import DOCXDocumentReader


class DOCXDocumentReaderTest(TestCase):
    def test_table_stays_between_its_heading_and_the_next_paragraph(self):
        document = Document()
        document.add_heading("Transport zones")
        table = document.add_table(rows=2, cols=2)
        table.cell(0, 0).merge(table.cell(0, 1)).text = "Delivery rates"
        table.cell(1, 0).text = "Local"
        table.cell(1, 1).text = "CHF 50"
        document.add_paragraph("Payment terms apply.")
        content = BytesIO()
        document.save(content)

        self.assertEqual(
            DOCXDocumentReader().read_text(content.getvalue()),
            "Transport zones\nDelivery rates\nLocal | CHF 50\nPayment terms apply.",
        )
