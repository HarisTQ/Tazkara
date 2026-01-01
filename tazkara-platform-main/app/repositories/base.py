"""
Base repository with common CRUD operations.
"""

from typing import Any, Dict, List, Optional, TypeVar, cast

from supabase import Client

T = TypeVar("T")


class BaseRepository:
    """Base repository class with common CRUD operations."""

    def __init__(self, client: Client, table_name: str):
        self.client = client
        self.table_name = table_name

    def _table(self) -> Any:
        """Get table reference."""
        return self.client.table(self.table_name)

    def get_by_id(self, id: str) -> Optional[Dict[str, Any]]:
        """Get a record by ID."""
        result = self._table().select("*").eq("id", id).single().execute()
        return cast(Optional[Dict[str, Any]], result.data)

    def get_all(
        self,
        limit: int = 100,
        offset: int = 0,
        order_by: str = "created_at",
        ascending: bool = False,
    ) -> List[Dict[str, Any]]:
        """Get all records with pagination."""
        query = self._table().select("*")
        query = query.order(order_by, desc=not ascending)
        query = query.range(offset, offset + limit - 1)
        result = query.execute()
        return result.data or []

    def create(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """Create a new record."""
        result = self._table().insert(data).execute()
        return cast(Dict[str, Any], result.data[0] if result.data else {})

    def update(self, id: str, data: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """Update a record."""
        result = self._table().update(data).eq("id", id).execute()
        return result.data[0] if result.data else None

    def delete(self, id: str) -> bool:
        """Delete a record."""
        result = self._table().delete().eq("id", id).execute()
        return len(result.data) > 0 if result.data else False

    def exists(self, id: str) -> bool:
        """Check if a record exists."""
        result = self._table().select("id").eq("id", id).single().execute()
        return result.data is not None
