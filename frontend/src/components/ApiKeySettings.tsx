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
    <details className="settings-card">
      <summary>
        <span>API key settings</span>
        <span className="settings-optional">Optional</span>
      </summary>
      <div className="settings-content">
        <label className="settings-label" htmlFor="api-key-input">API key</label>
        <input
          id="api-key-input"
          className="settings-input"
          type="password"
          value={apiKey}
          onChange={(e) => setApiKey(e.target.value)}
          placeholder="Paste your key"
          autoComplete="off"
        />
        <div className="settings-actions">
          <button className="settings-save" type="button" onClick={handleSave} disabled={saved || !apiKey}>
            {saved ? "Saved" : "Save key"}
          </button>
          <button className="settings-clear" type="button" onClick={handleClear} disabled={!apiKey}>
            Clear
          </button>
        </div>
        <p className="settings-help">
          Stored only in this browser. You only need a key if server authentication is enabled.
        </p>
        {saved && <span className="visually-hidden" role="status">API key setting updated.</span>}
      </div>
    </details>
  );
}
