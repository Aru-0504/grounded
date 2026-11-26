import React, { useState } from "react";
import { Chat } from "./components/Chat";
import { DocumentUpload } from "./components/DocumentUpload";
import { DocumentLibrary } from "./components/DocumentLibrary";
import { ApiKeySettings } from "./components/ApiKeySettings";
import "./App.css";

export default function App() {
  const [libraryVersion, setLibraryVersion] = useState(0);

  return (
    <div className="app-shell">
      <header className="topbar">
        <a className="brand" href="/" aria-label="Grounded home">
          <span className="brand-mark">G</span>
          <span className="brand-name">grounded<span className="brand-period">.</span></span>
        </a>
        <div className="topbar-context">
          <span className="status-dot" />
          Your private knowledge workspace
        </div>
      </header>

      <div className="workspace">
        <aside className="sidebar">
          <div className="sidebar-intro">
            <p className="eyebrow">YOUR WORKSPACE</p>
            <h1>Knowledge base</h1>
            <p>Bring your documents together and get answers you can trace back to the source.</p>
          </div>

          <DocumentUpload onUploaded={() => setLibraryVersion((version) => version + 1)} />
          <DocumentLibrary refreshToken={libraryVersion} />

          <div className="trust-card">
            <span className="trust-icon" aria-hidden="true">✓</span>
            <div>
              <strong>Grounded in your files</strong>
              <p>Answers include source references so you can verify the details.</p>
            </div>
          </div>

          <ApiKeySettings />

          <div className="sidebar-footer">
            <span className="status-dot" />
            Private workspace
          </div>
        </aside>

        <main className="main-content">
          <section className="chat-shell" aria-label="Document assistant">
            <div className="chat-heading">
              <div>
                <p className="eyebrow">DOCUMENT ASSISTANT</p>
                <h2>Ask your documents</h2>
              </div>
              <span className="assistant-badge"><span className="status-dot" /> Ready</span>
            </div>
            <Chat />
          </section>
        </main>
      </div>

      <footer className="app-footer">
        <span>Grounded</span>
        <span>Answers from your documents, with sources.</span>
      </footer>
    </div>
  );
}
