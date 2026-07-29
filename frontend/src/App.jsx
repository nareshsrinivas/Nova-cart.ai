import { useState } from "react";
import Login from "./pages/Login.jsx";
import Documents from "./pages/Documents.jsx";
import Chat from "./pages/Chat.jsx";

export default function App() {
  const [loggedIn, setLoggedIn] = useState(!!localStorage.getItem("novacart_token"));
  const [tab, setTab] = useState("chat");

  if (!loggedIn) {
    return <Login onLoggedIn={() => setLoggedIn(true)} />;
  }

  return (
    <div>
      <nav style={{ textAlign: "center", padding: 12, borderBottom: "1px solid #ddd" }}>
        <button onClick={() => setTab("chat")}>Chat</button>
        <button onClick={() => setTab("documents")}>Documents</button>
      </nav>
      {tab === "chat" ? <Chat /> : <Documents />}
    </div>
  );
}
