"""Spanner Graph Client Interface.
Supports both Google Cloud Spanner live instances with Cloud Spanner Graph and local in-memory emulator.
"""

from __future__ import annotations
import logging
from typing import Any, Dict, List, Optional
from config.settings import settings
from spanner_graph.gql_engine import graph_engine

logger = logging.getLogger("spanner_graph.client")


class SpannerGraphClient:
    """Unified client for Cloud Spanner Graph operations."""

    def __init__(
        self,
        project_id: Optional[str] = None,
        instance_id: Optional[str] = None,
        database_id: Optional[str] = None,
        use_emulator: bool = True,
    ):
        self.project_id = project_id or settings.GCP_PROJECT_ID
        self.instance_id = instance_id or settings.SPANNER_INSTANCE_ID
        self.database_id = database_id or settings.SPANNER_DATABASE_ID
        self.use_emulator = use_emulator or settings.USE_SPANNER_EMULATOR
        self._spanner_client = None
        self._database = None

        if not self.use_emulator:
            try:
                from google.cloud import spanner
                self._spanner_client = spanner.Client(project=self.project_id)
                instance = self._spanner_client.instance(self.instance_id)
                self._database = instance.database(self.database_id)
                logger.info(f"Connected to Cloud Spanner database: {self.database_id}")
            except Exception as e:
                logger.warning(f"Could not connect to live Cloud Spanner ({e}). Defaulting to emulator.")
                self.use_emulator = True

    def query(self, gql_query: str, params: Optional[Dict[str, Any]] = None) -> List[Dict[str, Any]]:
        """Executes a GQL query against Cloud Spanner Graph."""
        if not self.use_emulator and self._database:
            try:
                # Real Cloud Spanner Graph execution
                with self._database.snapshot() as snapshot:
                    results = snapshot.execute_sql(gql_query, params=params)
                    rows = [dict(zip([f.name for f in results.fields], row)) for row in results]
                    return rows
            except Exception as e:
                logger.error(f"Error querying live Cloud Spanner: {e}. Falling back to graph engine.", exc_info=True)

        # Fallback / Emulator execution
        return graph_engine.execute_gql(gql_query, params=params)

    def get_subgraph(self, patient_id: str) -> Dict[str, Any]:
        """Retrieves patient subgraph formatted for UI visualization."""
        return graph_engine.get_subgraph_for_visualization(patient_id)


# Global client instance
spanner_client = SpannerGraphClient()
