from abc import ABC, abstractmethod

from pydantic import BaseModel


class DocumentFile(BaseModel):
    content: bytes
    media_type: str


class DocumentFileStorage(ABC):
    """
    Read-only access to the document files, shared by all users. A file is identified by its path relative to the storage root, with "/"
    as separator (e.g. "offers/2024/offer-17.pdf"); files in subfolders are included. Reading a missing file raises NotFoundError.
    """

    @abstractmethod
    async def get_document_file_names(self) -> list[str]:
        pass

    @abstractmethod
    async def get_document_file_content(self, file_name: str) -> bytes:
        pass
