import React, { useState } from "react";
import { uploadDocument } from "../api/client";

export function DocumentUpload() {
  const [status, setStatus] = useState<string>("");
  const [batchMode, setBatchMode] = useState(false);

  async function handleSingleUpload(e: React.ChangeEvent<HTMLInputElement>) {
    const file = e.target.files?.[0];
    if (!file) return;
    setStatus("Uploading...");
    try {
      const result = await uploadDocument(file);
      setStatus(`Indexed ${file.name} (${result.chunks_indexed} chunks)`);
    } catch (err: any) {
      setStatus(`Upload failed: ${err.message || err}`);
    }
  }

  async function handleBatchUpload(e: React.ChangeEvent<HTMLInputElement>) {
    const files = Array.from(e.target.files || []);
    if (!files.length) return;
    
    setStatus(`Uploading ${files.length} documents...`);
    let successCount = 0;
    let totalChunks = 0;
    
    for (const file of files) {
      try {
        const result = await uploadDocument(file);
        successCount++;
        totalChunks += result.chunks_indexed || 0;
      } catch (err: any) {
        console.error(`Failed to upload ${file.name}:`, err);
      }
    }
    
    setStatus(`Indexed ${successCount}/${files.length} documents (${totalChunks} chunks)`);
  }

  return (
    <div>
      <div>
        <label>
          <input
            type="checkbox"
            checked={batchMode}
            onChange={(e) => setBatchMode(e.target.checked)}
          />
          Batch upload
        </label>
      </div>
      {batchMode ? (
        <input
          type="file"
          multiple
          onChange={handleBatchUpload}
          accept=".pdf,.docx,.html"
        />
      ) : (
        <input
          type="file"
          onChange={handleSingleUpload}
          accept=".pdf,.docx,.html"
        />
      )}
      {status && <p>{status}</p>}
    </div>
  );
}
