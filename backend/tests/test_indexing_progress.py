import asyncio
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import IsolatedAsyncioTestCase
from unittest.mock import AsyncMock, Mock

from auto_quote.controllers.document_index import DocumentIndexController
from auto_quote.documents.reader.document_reader import DocumentType
from auto_quote.documents.reader.txt import TXTDocumentReader
from auto_quote.models.file_system.document_file import FileSystemDocumentFileStorage
from auto_quote.models.json_file.indexed_document import JSONFileIndexedDocumentDatabase
from auto_quote.models.json_file.product import JSONFileProductDatabase


class IndexingProgressTest(IsolatedAsyncioTestCase):
    async def test_resume_after_offer(self):
        root = Path(self.enterContext(TemporaryDirectory()))
        files = FileSystemDocumentFileStorage(root / "documents")
        (files.folder / "a-offer.txt").write_text("Old offer")
        (files.folder / "b-datasheet.txt").write_text("Current datasheet")

        def open_controller(llm):
            return DocumentIndexController(
                files,
                JSONFileIndexedDocumentDatabase(root / "index.json"),
                JSONFileProductDatabase(root / "products.json"),
                document_vector_store=Mock(),
                document_readers={DocumentType.TXT: TXTDocumentReader()},
                llm=llm,
            )

        prices = [{"product_reference": ref, "unit_price": 10} for ref in ("A", "B")]
        offer = {"category": "offer", "summary": "", "products": [], "offer_prices": prices}
        llm = AsyncMock()
        llm.generate_json.side_effect = [offer, asyncio.CancelledError()]
        first = open_controller(llm)
        await first.start_document_indexing()
        with self.assertRaises(asyncio.CancelledError):
            await first.indexing_task

        products = [
            {"product_reference": ref, "unit_price": price, "description": "", "unit": "", "spec": []}
            for ref, price in [("A", 20), ("B", None)]
        ]
        llm = AsyncMock()
        llm.generate_json.return_value = {"category": "datasheet", "summary": "", "products": products, "offer_prices": []}
        resumed = open_controller(llm)
        self.assertEqual((await resumed.get_document_index_status()).pending_file_count, 1)
        run = await resumed.start_document_indexing()
        await resumed.indexing_task

        self.assertEqual(run.indexed_file_names, ["b-datasheet.txt"])
        self.assertEqual((run.processed_file_count, run.total_file_count), (1, 1))
        llm.generate_json.assert_awaited_once()
        catalogue = await resumed.product_database.get_products()
        self.assertEqual({item.product_reference: item.unit_price for item in catalogue}, {"A": 20, "B": 10})
