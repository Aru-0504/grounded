import React from "react";
import type { RetrievalDebug } from "../api/client";

export function RetrievalDebugPanel({ retrieval }: { retrieval: RetrievalDebug }) {
  return (
    <details>
      <summary>Retrieval debug</summary>
      <p><strong>Dense:</strong> {retrieval.dense.join(", ")}</p>
      <p><strong>BM25:</strong> {retrieval.bm25.join(", ")}</p>
      <p><strong>Fused:</strong> {retrieval.fused.join(", ")}</p>
      <p><strong>Reranked:</strong> {retrieval.reranked.join(", ")}</p>
    </details>
  );
}
