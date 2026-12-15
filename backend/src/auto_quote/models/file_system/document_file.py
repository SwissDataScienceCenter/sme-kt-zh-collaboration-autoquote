from pathlib import Path

from loguru import logger

from auto_quote.errors import NotFoundError
from auto_quote.models.document_file import DocumentFileStorage


ENTITY_NAME = "Document file"


class FileSystemDocumentFileStorage(DocumentFileStorage):
    def __init__(self, folder: Path):
        self.folder = folder.resolve()
        self.folder.mkdir(parents=True, exist_ok=True)

    async def get_document_file_names(self) -> list[str]:
        names = []
        for folder, directories, files in self.folder.walk():
            # Only descend into visible folders.
            directories[:] = [name for name in directories if not name.startswith(".")]
            for name in files:
                if name.startswith("."):
                    continue
                path = folder / name
                if path.is_file(follow_symlinks=False):
                    names.append(path.relative_to(self.folder).as_posix())
        return sorted(names)

    async def get_document_file_content(self, file_name: str) -> bytes:
        relative = Path(file_name)
        if relative.anchor:
            raise NotFoundError(entity_name=ENTITY_NAME, entity_id=file_name)
        try:
            path = (self.folder / relative).resolve(strict=True)
            document_path = path.relative_to(self.folder)
        except (OSError, ValueError) as error:
            raise NotFoundError(entity_name=ENTITY_NAME, entity_id=file_name) from error

        # The index lists visible files under their own relative names. A link or alias has a different resolved name.
        if document_path.as_posix() != file_name or any(part.startswith(".") for part in document_path.parts):
            raise NotFoundError(entity_name=ENTITY_NAME, entity_id=file_name)
        if not path.is_file():
            raise NotFoundError(entity_name=ENTITY_NAME, entity_id=file_name)
        try:
            return path.read_bytes()
        except OSError as e:
            logger.error(f"Error reading document file {file_name}: {e}")
            raise
