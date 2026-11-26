import React from "react";
import type { RetrievalDebug } from "../api/client";

export function RetrievalDebugPanel({ retrieval }: { retrieval: RetrievalDebug }) {
  const stages = [
    { label: "Dense", values: retrieval.dense },
    { label: "BM25", values: retrieval.bm25 },
    { label: "Fused", values: retrieval.fused },
    { label: "Reranked", values: retrieval.reranked },
  ];

  return (
    <details className="debug-panel">
      <summary>How this answer was found</summary>
      <div className="debug-stages">
        {stages.map((stage) => (
          <div className="debug-stage" key={stage.label}>
            <strong>{stage.label}</strong>
            <span>{stage.values.length} chunks</span>
            <p>{stage.values.length ? stage.values.join(", ") : "No matching chunks"}</p>
          </div>
        ))}
      </div>
    </details>
  );
}
