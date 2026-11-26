import React, { useState } from "react";
import { uploadDocument } from "../api/client";

export function DocumentUpload({ onUploaded }: { onUploaded: () => void }) {
  const [status, setStatus] = useState<string>("");
  const [batchMode, setBatchMode] = useState(false);
  const [uploading, setUploading] = useState(false);
  const [uploadFailed, setUploadFailed] = useState(false);

  async function handleSingleUpload(e: React.ChangeEvent<HTMLInputElement>) {
    const file = e.target.files?.[0];
    if (!file) return;
    const input = e.currentTarget;
    setUploading(true);
    setUploadFailed(false);
    setStatus(`Uploading ${file.name}…`);
    try {
      const result = await uploadDocument(file);
      setStatus(`Indexed ${file.name} (${result.chunks_indexed} chunks)`);
      onUploaded();
    } catch (error) {
      setUploadFailed(true);
      setStatus(`Upload failed: ${error instanceof Error ? error.message : String(error)}`);
    } finally {
      setUploading(false);
      input.value = "";
    }
  }

  async function handleBatchUpload(e: React.ChangeEvent<HTMLInputElement>) {
    const files = Array.from(e.target.files || []);
    if (!files.length) return;

    const input = e.currentTarget;
    setUploading(true);
    setUploadFailed(false);
    setStatus(`Uploading ${files.length} documents…`);
    let successCount = 0;
    let totalChunks = 0;
    let failedCount = 0;

    for (const file of files) {
      try {
        const result = await uploadDocument(file);
        successCount++;
        totalChunks += result.chunks_indexed || 0;
      } catch (error) {
        failedCount++;
        console.error(`Failed to upload ${file.name}:`, error);
      }
    }

    setUploadFailed(failedCount > 0);
    setStatus(
      `Indexed ${successCount}/${files.length} documents (${totalChunks} chunks)` +
      (failedCount ? ` · ${failedCount} failed` : "")
    );
    if (successCount > 0) onUploaded();
    setUploading(false);
    input.value = "";
  }

  return (
    <section className="upload-card">
      <div className="section-heading">
        <span className="section-number">01</span>
        <div>
          <h2>Add documents</h2>
          <p>Build your searchable knowledge base.</p>
        </div>
      </div>

      <div className="upload-mode" role="group" aria-label="Upload mode">
        <button
          type="button"
          aria-pressed={!batchMode}
          className={!batchMode ? "mode-active" : ""}
          onClick={() => setBatchMode(false)}
        >
          Single file
        </button>
        <button
          type="button"
          aria-pressed={batchMode}
          className={batchMode ? "mode-active" : ""}
          onClick={() => setBatchMode(true)}
        >
          Multiple
        </button>
      </div>

      <label className={`upload-dropzone ${uploading ? "upload-disabled" : ""}`} htmlFor="document-file-input">
        <span className="upload-icon" aria-hidden="true">{uploading ? "…" : "↑"}</span>
        <span className="upload-title">{uploading ? "Uploading documents" : "Choose files to upload"}</span>
        <span className="upload-subtitle">{batchMode ? "Select multiple documents" : "Select one document"}</span>
        <input
          id="document-file-input"
          className="visually-hidden"
          type="file"
          multiple={batchMode}
          disabled={uploading}
          onChange={batchMode ? handleBatchUpload : handleSingleUpload}
          accept=".pdf,.docx,.html,.htm"
        />
      </label>

      <p className="file-types">PDF, DOCX, and HTML files</p>
      {status && (
        <p className={`upload-status ${uploadFailed ? "status-error" : ""}`} role="status" aria-live="polite">
          {status}
        </p>
      )}
    </section>
  );
}
