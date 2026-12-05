from typing import Any, Dict, List, Optional

# The collection is created by `db.chroma.init_chroma()` at application
# startup. Importing the module (instead of the value) keeps this reference
# valid - a `from db.chroma import knowledge_collection` would keep the
# `None` that was bound at import time.
import db.chroma


class ChromaService:

    @staticmethod
    def _get_collection():
        collection = db.chroma.knowledge_collection
        if collection is None:
            raise RuntimeError(
                "ChromaDB is not initialized. Run init_chroma() first."
            )
        return collection

    @classmethod
    def upsert_documents(
        cls,
        documents: List[str],
        metadatas: List[Dict[str, Any]],
        ids: List[str],
    ) -> bool:
        """إضافة أو تحديث قطع النصوص (Chunks) مع بياناتها الوصفية."""
        collection = cls._get_collection()
        collection.upsert(
            documents=documents,
            metadatas=metadatas,
            ids=ids,
        )
        return True

    @classmethod
    def query_similarity(
        cls,
        query_text: str,
        n_results: int = 4,
        where_filter: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        """بحث دلالي مع إمكانية التصفية بناء على الـ metadata (مثل role أو section)."""
        collection = cls._get_collection()
        results = collection.query(
            query_texts=[query_text],
            n_results=n_results,
            where=where_filter,
            include=["documents", "metadatas", "distances"],
        )
        return results

    @classmethod
    def delete_by_ids(cls, ids: List[str]) -> bool:
        """حذف مستندات محددة بواسطة معرّفاتها."""
        collection = cls._get_collection()
        collection.delete(ids=ids)
        return True

    @classmethod
    def delete_by_filter(cls, where_filter: Dict[str, Any]) -> bool:
        """حذف مستندات مطابقة لشرط معين (مثلاً حذف كل ما يخص ملف معين: {'file_id': '123'})."""
        collection = cls._get_collection()
        collection.delete(where=where_filter)
        return True

    @classmethod
    def get_by_ids(
        cls, ids: List[str], where_filter: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """جلب بيانات وميتاداتا مستندات محددة دون إجراء بحث دلالي."""
        collection = cls._get_collection()
        return collection.get(
            ids=ids,
            where=where_filter,
            include=["documents", "metadatas"],
        )

    @classmethod
    def count(cls) -> int:
        """إرجاع إجمالي عدد الـ Chunks المخزنة في الكولكشن."""
        collection = cls._get_collection()
        return collection.count()

    @classmethod
    def reset_collection(cls) -> bool:
        """حذف جميع السجلات داخل الكولكشن بالكامل."""
        collection = cls._get_collection()
        all_data = collection.get()
        if all_data["ids"]:
            collection.delete(ids=all_data["ids"])
        return True