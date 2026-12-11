from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import IsolatedAsyncioTestCase

from auto_quote.errors import NotFoundError
from auto_quote.models.file_system.document_file import FileSystemDocumentFileStorage


class DocumentFolderTest(IsolatedAsyncioTestCase):
    def setUp(self):
        root = Path(self.enterContext(TemporaryDirectory()))
        self.storage = FileSystemDocumentFileStorage(root / "documents")

    async def test_lists_and_reads_offers_by_relative_path(self):
        folder = self.storage.folder
        (folder / "project").mkdir()
        (folder / "offer.txt").write_bytes(b"original")
        (folder / "project/offer.txt").write_bytes(b"revision")

        self.assertEqual(await self.storage.get_document_file_names(), ["offer.txt", "project/offer.txt"])
        self.assertEqual(await self.storage.get_document_file_content("project/offer.txt"), b"revision")

    async def test_hidden_and_outside_files_are_excluded(self):
        folder = self.storage.folder
        (folder / ".draft").mkdir()
        (folder / ".draft/offer.txt").touch()
        (folder.parent / "outside.txt").touch()

        self.assertEqual(await self.storage.get_document_file_names(), [])
        for name in [".draft/offer.txt", "../outside.txt"]:
            with self.subTest(name=name), self.assertRaises(NotFoundError):
                await self.storage.get_document_file_content(name)

    async def test_symlink_is_excluded_even_if_its_target_is_visible(self):
        folder = self.storage.folder
        (folder / "offer.txt").touch()
        try:
            (folder / "alias.txt").symlink_to(folder / "offer.txt")
        except OSError as error:
            self.skipTest(f"Cannot create symlinks on this filesystem: {error}")

        self.assertEqual(await self.storage.get_document_file_names(), ["offer.txt"])
        with self.assertRaises(NotFoundError):
            await self.storage.get_document_file_content("alias.txt")
