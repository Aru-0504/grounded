import React from "react";
import { Chat } from "./components/Chat";
import { DocumentUpload } from "./components/DocumentUpload";
import { ApiKeySettings } from "./components/ApiKeySettings";

export default function App() {
  return (
    <div style={{ maxWidth: 700, margin: "40px auto", fontFamily: "sans-serif" }}>
      <h1>Grounded</h1>
      <p>RAG over your documentation, with hybrid retrieval and verified citations.</p>
      <ApiKeySettings />
      <DocumentUpload />
      <hr />
      <Chat />
    </div>
  );
}
