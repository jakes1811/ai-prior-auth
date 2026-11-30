import hashlib
import logging
import re
from pathlib import Path

import fitz
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.exceptions import AppError
from app.models import Policy
from app.repositories.rag import PolicyChunkRepository

logger = logging.getLogger(__name__)

class PolicyService:
    def __init__(self, chunks: PolicyChunkRepository) -> None:
        self.chunks = chunks
        self.settings = get_settings()
        self.settings.policy_storage_dir.mkdir(parents=True, exist_ok=True)

    def index_policies(self, db: Session) -> int:
        policies = list(db.scalars(select(Policy)))
        resolved_policies: list[tuple[Policy, Path]] = []

        # Validate every source before deleting existing chunks so a missing
        # file can never turn a previously indexed policy into zero evidence.
        indexed = 0
        for policy in policies:
            path = (self.settings.storage_dir / policy.source).resolve()
            if not path.is_file():
                logger.error(
                    "Policy indexing source missing: policy_id=%s payer=%r "
                    "title=%r source=%r resolved_path=%s",
                    policy.id,
                    policy.payer,
                    policy.title,
                    policy.source,
                    path,
                )
                raise AppError(
                    409,
                    f"Cannot index policy {policy.id}: source file is missing ({policy.source})",
                )
            logger.info(
                "Policy indexing source resolved: policy_id=%s payer=%r "
                "title=%r path=%s",
                policy.id,
                policy.payer,
                policy.title,
                path,
            )
            resolved_policies.append((policy, path))

        for policy, path in resolved_policies:
            self.chunks.delete_for_policy(db, policy.id)
            policy_chunk_count = 0
            for page, section, content in self._read_and_chunk(path):
                key = hashlib.sha256(f"{policy.id}:{page}:{section}:{content}".encode()).hexdigest()
                self.chunks.create(db, {"policy_id": policy.id, "search_key": key, "payer": policy.payer, "policy_name": policy.title, "content": content, "page_number": page, "section": section, "effective_date": None, "category": policy.category})
                indexed += 1
                policy_chunk_count += 1
            logger.info(
                "Policy indexed: policy_id=%s payer=%r title=%r chunks=%s",
                policy.id,
                policy.payer,
                policy.title,
                policy_chunk_count,
            )
        db.commit()
        return indexed

    def _read_and_chunk(self, path: Path) -> list[tuple[int, str, str]]:
        if path.suffix.lower() == ".pdf":
            with fitz.open(path) as document: pages = [page.get_text() for page in document]
        else: pages = [path.read_text(encoding="utf-8")]
        chunks: list[tuple[int, str, str]] = []
        for page_number, text in enumerate(pages, 1):
            section = "Policy requirements"
            words = re.findall(r"\S+", text)
            for start in range(0, len(words), 650):
                segment = " ".join(words[start:start + 800])
                if segment: chunks.append((page_number, section, segment))
        return chunks


def get_policy_service() -> PolicyService:
    return PolicyService(PolicyChunkRepository())
