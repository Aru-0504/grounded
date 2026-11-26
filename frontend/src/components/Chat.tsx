import React, { useState } from "react";
import { queryGrounded, queryGroundedStream, type QueryResponse, type Citation } from "../api/client";
import { SourcePreview } from "./SourcePreview";
import { RetrievalDebugPanel } from "./RetrievalDebugPanel";

const suggestedQuestions = [
  "What are the key points in my documents?",
  "Summarize the main policies",
  "What details should I know?",
];

export function Chat() {
  const [question, setQuestion] = useState("");
  const [submittedQuestion, setSubmittedQuestion] = useState("");
  const [result, setResult] = useState<QueryResponse | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [streamingAnswer, setStreamingAnswer] = useState("");
  const [streamingCitations, setStreamingCitations] = useState<Citation[]>([]);

  async function handleAsk(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const prompt = question.trim();
    if (!prompt || loading) return;

    setLoading(true);
    setError("");
    setSubmittedQuestion(prompt);
    setStreamingAnswer("");
    setStreamingCitations([]);
    setResult(null);

    try {
      await queryGroundedStream(
        prompt,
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
    } catch (streamError) {
      console.error("Streaming failed, falling back to non-streaming", streamError);
      setStreamingAnswer("");
      setStreamingCitations([]);
      try {
        const response = await queryGrounded(prompt);
        setResult(response);
      } catch (requestError) {
        setError(
          requestError instanceof Error
            ? requestError.message
            : "Something went wrong while contacting the assistant."
        );
      }
    } finally {
      setLoading(false);
    }
  }

  const displayAnswer = streamingAnswer || result?.answer || "";
  const displayCitations = streamingCitations.length > 0 ? streamingCitations : result?.citations || [];
  const displayRetrieval = result?.retrieval;
  const isAbstained = result?.abstained || false;

  return (
    <div className="chat-content">
      <div className="conversation" aria-live="polite">
        {!displayAnswer && !loading && !error ? (
          <div className="welcome-state">
            <div className="welcome-symbol" aria-hidden="true">✦</div>
            <p className="eyebrow">A LITTLE MORE CLARITY</p>
            <h3>What would you like to know?</h3>
            <p className="welcome-copy">
              Ask a question about your uploaded documents. Grounded searches across your sources and shows where answers come from.
            </p>
            <div className="suggested-questions" aria-label="Suggested questions">
              {suggestedQuestions.map((suggestion) => (
                <button
                  className="suggestion-chip"
                  key={suggestion}
                  onClick={() => setQuestion(suggestion)}
                  type="button"
                >
                  {suggestion}
                  <span aria-hidden="true">↗</span>
                </button>
              ))}
            </div>
          </div>
        ) : (
          <div className="answer-layout">
            <div className="question-card">
              <span className="message-label">YOUR QUESTION</span>
              <p>{submittedQuestion}</p>
            </div>

            {loading && !displayAnswer && (
              <div className="thinking-card" role="status">
                <span className="thinking-indicator"><i /><i /><i /></span>
                Searching your documents and preparing an answer…
              </div>
            )}

            {displayAnswer && (
              <article className="answer-card">
                <div className="answer-heading">
                  <span className="answer-mark" aria-hidden="true">✦</span>
                  <span className="message-label">GROUNDED ANSWER</span>
                  {isAbstained && <span className="abstained-badge">Not enough evidence</span>}
                </div>
                <p className="answer-copy">{displayAnswer}</p>
                <SourcePreview citations={displayCitations} />
                {displayRetrieval && <RetrievalDebugPanel retrieval={displayRetrieval} />}
              </article>
            )}
          </div>
        )}

        {error && <div className="error-banner" role="alert">{error}</div>}
      </div>

      <form className="composer" onSubmit={handleAsk}>
        <label className="visually-hidden" htmlFor="question-input">Ask your documents</label>
        <textarea
          id="question-input"
          value={question}
          onChange={(event) => setQuestion(event.target.value)}
          placeholder="Ask anything about your documents…"
          rows={2}
          disabled={loading}
        />
        <div className="composer-footer">
          <span className="composer-hint">Answers are generated from your indexed sources.</span>
          <button className="ask-button" type="submit" disabled={loading || !question.trim()}>
            {loading ? "Thinking…" : "Ask Grounded"}
            {!loading && <span aria-hidden="true">↑</span>}
          </button>
        </div>
      </form>
    </div>
  );
}
