import React from "react";
import type { Citation } from "../api/client";

export function SourcePreview({ citations }: { citations: Citation[] }) {
  if (citations.length === 0) return null;

  return (
    <section className="sources-section" aria-label="Answer sources">
      <div className="sources-heading">
        <h3>Sources</h3>
        <span>{citations.length} reference{citations.length === 1 ? "" : "s"}</span>
      </div>
      <ul className="source-list">
        {citations.map((c, i) => (
          <li className="source-item" key={`${c.document}-${c.page}-${c.section}-${i}`}>
            <span className="source-symbol" aria-hidden="true">↗</span>
            <span className="source-details">
              <strong>{c.document}</strong>
              <span>
                {c.page != null ? `Page ${c.page}` : ""}
                {c.page != null && c.section ? " · " : ""}
                {c.section || ""}
              </span>
            </span>
            {c.verified === true && <span className="citation-badge citation-verified">Verified</span>}
            {c.verified === false && <span className="citation-badge citation-unverified">Unverified</span>}
            {c.verified === null && <span className="citation-badge citation-uncertain">Uncertain</span>}
          </li>
        ))}
      </ul>
    </section>
  );
}
