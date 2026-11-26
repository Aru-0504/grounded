import { useState } from "react";

export function ApiKeySettings() {
  const [apiKey, setApiKey] = useState(() => {
    return localStorage.getItem("grounded_api_key") || "";
  });
  const [saved, setSaved] = useState(false);

  function handleSave() {
    localStorage.setItem("grounded_api_key", apiKey);
    setSaved(true);
    setTimeout(() => setSaved(false), 2000);
  }

  function handleClear() {
    setApiKey("");
    localStorage.removeItem("grounded_api_key");
    setSaved(true);
    setTimeout(() => setSaved(false), 2000);
  }

  return (
    <div style={{ marginBottom: "20px", padding: "10px", border: "1px solid #ddd", borderRadius: "4px" }}>
      <h3>API Key Settings</h3>
      <div style={{ display: "flex", gap: "10px", alignItems: "center" }}>
        <input
          type="password"
          value={apiKey}
          onChange={(e) => setApiKey(e.target.value)}
          placeholder="Enter API key (if authentication is enabled)"
          style={{ flex: 1, padding: "8px" }}
        />
        <button onClick={handleSave} disabled={saved}>
          {saved ? "Saved!" : "Save"}
        </button>
        <button onClick={handleClear} disabled={!apiKey}>
          Clear
        </button>
      </div>
      <p style={{ fontSize: "12px", color: "#666", marginTop: "5px" }}>
        API key is stored locally in your browser. Required only if server authentication is enabled.
      </p>
    </div>
  );
}
