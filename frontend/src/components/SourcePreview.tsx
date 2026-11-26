import React from "react";
import type { Citation } from "../api/client";

export function SourcePreview({ citations }: { citations: Citation[] }) {
  if (citations.length === 0) return null;

  return (
    <div>
      <h4>Sources</h4>
      <ul>
        {citations.map((c, i) => (
          <li key={i}>
            {c.document}
            {c.page != null ? `, p.${c.page}` : ""}
            {c.section ? ` — ${c.section}` : ""}{" "}
            {c.verified === true && <span>✓ verified</span>}
            {c.verified === false && <span>⚠ unverified</span>}
            {c.verified === null && <span>? uncertain</span>}
          </li>
        ))}
      </ul>
    </div>
  );
}
