export interface Citation {
  document: string;
  page: number | null;
  section: string | null;
  verified: boolean | null;
  verification_reason: string | null;
}

export interface RetrievalDebug {
  dense: string[];
  bm25: string[];
  fused: string[];
  reranked: string[];
}

export interface QueryResponse {
  answer: string;
  citations: Citation[];
  abstained: boolean;
  retrieval: RetrievalDebug;
}

export interface DocumentItem {
  document: string;
  chunks_indexed: number;
  size_bytes: number;
  indexed: boolean;
}

const API_BASE = "/api";

// Get API key from localStorage if available
function getApiKey(): string | null {
  return localStorage.getItem("grounded_api_key");
}

function getHeaders(): Record<string, string> {
  const headers: Record<string, string> = { "Content-Type": "application/json" };
  const apiKey = getApiKey();
  if (apiKey) {
    headers["X-API-Key"] = apiKey;
  }
  return headers;
}

export async function queryGrounded(question: string): Promise<QueryResponse> {
  try {
    const res = await fetch(`${API_BASE}/query`, {
      method: "POST",
      headers: getHeaders(),
      body: JSON.stringify({ question }),
    });
    if (!res.ok) {
      const errorText = await res.text().catch(() => "");
      throw new Error(`Server returned ${res.status}: ${errorText || res.statusText}`);
    }
    return res.json();
  } catch (err: any) {
    if (err.message?.startsWith("Server returned")) throw err;
    throw new Error("Cannot reach backend server. Please verify the backend is running on port 8000.");
  }
}

export async function queryGroundedStream(
  question: string,
  onChunk: (chunk: string) => void,
  onCitations: (citations: Citation[]) => void,
  onDone: () => void
): Promise<void> {
  try {
    const res = await fetch(`${API_BASE}/query/stream`, {
      method: "POST",
      headers: getHeaders(),
      body: JSON.stringify({ question }),
    });
    if (!res.ok) {
      const errorText = await res.text().catch(() => "");
      throw new Error(`Server returned ${res.status}: ${errorText || res.statusText}`);
    }

    const reader = res.body?.getReader();
    const decoder = new TextDecoder();

    if (!reader) {
      throw new Error("Response body is not readable");
    }

    while (true) {
      const { done, value } = await reader.read();
      if (done) break;

      const chunk = decoder.decode(value);
      const lines = chunk.split("\n");

      for (const line of lines) {
        if (line.startsWith("data: ")) {
          const data = line.slice(6);
          if (data === "[DONE]") {
            onDone();
            return;
          } else if (data.startsWith("[CITATIONS]")) {
            const citationsJson = data.slice("[CITATIONS]".length);
            const citations = JSON.parse(citationsJson);
            onCitations(citations);
          } else {
            onChunk(data);
          }
        }
      }
    }
  } catch (err: any) {
    if (err.message?.startsWith("Server returned")) throw err;
    throw new Error("Cannot reach backend server. Please verify the backend is running on port 8000.");
  }
}

export async function uploadDocument(file: File): Promise<{ document: string; chunks_indexed: number }> {
  const formData = new FormData();
  formData.append("file", file);
  const headers = getHeaders();
  delete headers["Content-Type"]; // Let browser set multipart boundary
  try {
    const res = await fetch(`${API_BASE}/documents/upload`, {
      method: "POST",
      headers,
      body: formData,
    });
    if (!res.ok) {
      const errorText = await res.text().catch(() => "");
      throw new Error(`Server returned ${res.status}: ${errorText || res.statusText}`);
    }
    return res.json();
  } catch (err: any) {
    if (err.message?.startsWith("Server returned")) throw err;
    throw new Error("Cannot reach backend server. Please verify the backend is running on port 8000.");
  }
}

export async function listDocuments(): Promise<DocumentItem[]> {
  const res = await fetch(`${API_BASE}/documents`, { headers: getHeaders() });
  if (!res.ok) {
    const errorText = await res.text().catch(() => "");
    throw new Error(`Server returned ${res.status}: ${errorText || res.statusText}`);
  }
  return res.json();
}

export async function reindexDocument(document: string): Promise<void> {
  const res = await fetch(`${API_BASE}/documents/index/${encodeURIComponent(document)}`, {
    method: "POST",
    headers: getHeaders(),
  });
  if (!res.ok) {
    const errorText = await res.text().catch(() => "");
    throw new Error(`Server returned ${res.status}: ${errorText || res.statusText}`);
  }
}

export async function deleteDocument(document: string): Promise<void> {
  const res = await fetch(`${API_BASE}/documents/${encodeURIComponent(document)}`, {
    method: "DELETE",
    headers: getHeaders(),
  });
  if (!res.ok) {
    const errorText = await res.text().catch(() => "");
    throw new Error(`Server returned ${res.status}: ${errorText || res.statusText}`);
  }
}
