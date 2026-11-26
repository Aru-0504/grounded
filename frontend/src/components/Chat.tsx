import React, { useState } from "react";
import { queryGrounded, queryGroundedStream, type QueryResponse, type Citation } from "../api/client";
import { SourcePreview } from "./SourcePreview";
import { RetrievalDebugPanel } from "./RetrievalDebugPanel";

export function Chat() {
  const [question, setQuestion] = useState("");
  const [result, setResult] = useState<QueryResponse | null>(null);
  const [loading, setLoading] = useState(false);
  const [streamingAnswer, setStreamingAnswer] = useState("");
  const [streamingCitations, setStreamingCitations] = useState<Citation[]>([]);

  async function handleAsk() {
    if (!question.trim()) return;
    setLoading(true);
    setStreamingAnswer("");
    setStreamingCitations([]);
    setResult(null);

    try {
      await queryGroundedStream(
        question,
        (chunk) => {
          setStreamingAnswer((prev) => prev + chunk);
        },
        (citations) => {
          setStreamingCitations(citations);
        },
        () => {
          setLoading(false);
        }
      );
    } catch (err) {
      setLoading(false);
      console.error("Streaming failed, falling back to non-streaming", err);
      // Fallback to non-streaming
      const res = await queryGrounded(question);
      setResult(res);
    }
  }

  const displayAnswer = streamingAnswer || result?.answer || "";
  const displayCitations = streamingCitations.length > 0 ? streamingCitations : result?.citations || [];
  const displayRetrieval = result?.retrieval;
  const isAbstained = result?.abstained || false;

  return (
    <div>
      <input
        value={question}
        onChange={(e) => setQuestion(e.target.value)}
        placeholder="Ask a question about the documentation..."
      />
      <button onClick={handleAsk} disabled={loading}>
        {loading ? "Thinking..." : "Ask"}
      </button>

      {displayAnswer && (
        <div>
          {isAbstained && <p><em>No answer found in the documentation.</em></p>}
          <p>{displayAnswer}</p>
          <SourcePreview citations={displayCitations} />
          {displayRetrieval && <RetrievalDebugPanel retrieval={displayRetrieval} />}
        </div>
      )}
    </div>
  );
}
