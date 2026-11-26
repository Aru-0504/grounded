import { useCallback, useEffect, useState } from "react";
import {
  deleteDocument,
  listDocuments,
  reindexDocument,
  type DocumentItem,
} from "../api/client";

function formatFileSize(sizeBytes: number): string {
  if (sizeBytes < 1024 * 1024) {
    return `${Math.max(1, Math.round(sizeBytes / 1024))} KB`;
  }
  return `${(sizeBytes / (1024 * 1024)).toFixed(1)} MB`;
}

export function DocumentLibrary({ refreshToken }: { refreshToken: number }) {
  const [documents, setDocuments] = useState<DocumentItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [busyDocument, setBusyDocument] = useState<string | null>(null);
  const [error, setError] = useState("");

  const refresh = useCallback(async () => {
    setLoading(true);
    setError("");
    try {
      setDocuments(await listDocuments());
    } catch (requestError) {
      setError(
        requestError instanceof Error
          ? requestError.message
          : "Could not load the document library."
      );
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void refresh();
  }, [refresh, refreshToken]);

  async function handleReindex(document: string) {
    setBusyDocument(document);
    setError("");
    try {
      await reindexDocument(document);
      await refresh();
    } catch (requestError) {
      setError(
        requestError instanceof Error
          ? requestError.message
          : `Could not reindex ${document}.`
      );
    } finally {
      setBusyDocument(null);
    }
  }

  async function handleDelete(document: string) {
    if (!window.confirm(`Remove "${document}" and its indexed chunks?`)) return;

    setBusyDocument(document);
    setError("");
    try {
      await deleteDocument(document);
      await refresh();
    } catch (requestError) {
      setError(
        requestError instanceof Error
          ? requestError.message
          : `Could not remove ${document}.`
      );
    } finally {
      setBusyDocument(null);
    }
  }

  return (
    <section className="library-card" aria-labelledby="library-title">
      <div className="library-heading">
        <div>
          <h2 id="library-title">Your documents</h2>
          <p>{documents.length} {documents.length === 1 ? "file" : "files"} in your library</p>
        </div>
        <button
          className="library-refresh"
          type="button"
          onClick={() => void refresh()}
          disabled={loading}
          aria-label="Refresh document library"
          title="Refresh"
        >
          ↻
        </button>
      </div>

      {loading ? (
        <p className="library-message" role="status">Loading documents…</p>
      ) : error ? (
        <div className="library-error" role="alert">
          <p>{error}</p>
          <button type="button" onClick={() => void refresh()}>Try again</button>
        </div>
      ) : documents.length === 0 ? (
        <p className="library-message">Your uploaded documents will appear here.</p>
      ) : (
        <ul className="document-list">
          {documents.map((document) => {
            const busy = busyDocument === document.document;
            return (
              <li className="document-row" key={document.document}>
                <span className="document-file-icon" aria-hidden="true">▤</span>
                <div className="document-info">
                  <strong title={document.document}>{document.document}</strong>
                  <span>
                    {document.indexed
                      ? `${document.chunks_indexed} chunks · `
                      : "Not indexed · "}
                    {formatFileSize(document.size_bytes)}
                  </span>
                </div>
                <div className="document-actions">
                  <button
                    type="button"
                    onClick={() => void handleReindex(document.document)}
                    disabled={busy || loading}
                    aria-label={`Reindex ${document.document}`}
                    title="Reindex"
                  >
                    {busy ? "…" : "↻"}
                  </button>
                  <button
                    type="button"
                    onClick={() => void handleDelete(document.document)}
                    disabled={busy || loading}
                    aria-label={`Remove ${document.document}`}
                    title="Remove"
                  >
                    ×
                  </button>
                </div>
              </li>
            );
          })}
        </ul>
      )}
    </section>
  );
}
