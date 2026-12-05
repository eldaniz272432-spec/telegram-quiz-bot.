import { useEffect, useState } from "react";
import WebApp from "@twa-dev/sdk";
import { getHealth } from "@/api/client";

export default function App() {
  const [apiStatus, setApiStatus] = useState<string>("проверка...");

  useEffect(() => {
    WebApp.ready();
    WebApp.expand();
    getHealth()
      .then((data) => setApiStatus(JSON.stringify(data)))
      .catch(() => setApiStatus("API недоступен"));
  }, []);

  return (
    <main style={{ padding: 16, fontFamily: "system-ui, sans-serif" }}>
      <h1>MY PATH — SPORT QUEST</h1>
      <p>Mini App (React + TypeScript). Sprint 1: заготовка UI.</p>
      <p>
        <strong>Backend:</strong> {apiStatus}
      </p>
    </main>
  );
}