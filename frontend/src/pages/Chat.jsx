import { useState } from "react";
import { askQuestion } from "../services/api";

export default function Chat() {
  const [question, setQuestion] = useState("");
  const [conversationId, setConversationId] = useState(null);
  const [history, setHistory] = useState([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  async function handleAsk(e) {
    e.preventDefault();
    if (!question.trim()) return;
    setLoading(true);
    setError("");
    try {
      const response = await askQuestion(question, conversationId);
      setConversationId(response.conversation_id);
      setHistory((h) => [...h, { question, response }]);
      setQuestion("");
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }

  return (
    <div style={{ maxWidth: 700, margin: "40px auto", fontFamily: "sans-serif" }}>
      <h2>AI Chat</h2>
      <form onSubmit={handleAsk} style={{ marginBottom: 24 }}>
        <input
          value={question}
          onChange={(e) => setQuestion(e.target.value)}
          placeholder="Why did refunds increase in March?"
          style={{ width: "80%" }}
        />
        <button type="submit" disabled={loading}>
          {loading ? "Thinking..." : "Ask"}
        </button>
      </form>
      {error && <p style={{ color: "red" }}>{error}</p>}

      {history.map((item, idx) => (
        <div key={idx} style={{ border: "1px solid #ddd", borderRadius: 8, padding: 12, marginBottom: 12 }}>
          <p><strong>Q:</strong> {item.question}</p>
          <p><strong>A:</strong> {item.response.answer}</p>
          <p>
            <strong>Confidence:</strong> {(item.response.confidence * 100).toFixed(0)}%{" "}
            {item.response.missing_evidence && <span style={{ color: "orange" }}>(evidence incomplete)</span>}
          </p>
          <details>
            <summary>Citations ({item.response.citations.length})</summary>
            <ul>
              {item.response.citations.map((c, i) => (
                <li key={i}>
                  {c.document} — {c.chunk_id}: <em>{c.snippet}</em>
                </li>
              ))}
            </ul>
          </details>
        </div>
      ))}
    </div>
  );
}
