import { useState, useEffect } from "react";
import ChatMessage from "./ChatMessage";

export default function Chatbot() {
  const [messages, setMessages] = useState([
    { sender: "bot", text: "Hello! I'm your AI personality assistant. Tell me about yourself." }
  ]);

  const [input, setInput] = useState("");

  const sendMessage = async () => {
    if (!input.trim()) return;

    // Display user message immediately
    const newMsgs = [...messages, { sender: "user", text: input }];
    setMessages(newMsgs);

    const userText = input;
    setInput("");

    // Send to backend
    const response = await fetch("http://localhost:5000/api/chatbot", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ message: userText })
    });

    const data = await response.json();

    // Display bot response
    setMessages((prev) => [...prev, { sender: "bot", text: data.reply }]);
  };

  return (
    <div className="h-screen flex flex-col bg-gray-100">
      {/* CHAT BOX */}
      <div className="flex-1 overflow-y-auto p-5">
        {messages.map((m, i) => (
          <ChatMessage key={i} sender={m.sender} text={m.text} />
        ))}
      </div>

      {/* INPUT */}
      <div className="p-4 bg-white shadow-md flex gap-2">
        <input
          className="flex-1 border rounded-xl px-4 py-2"
          placeholder="Write a message..."
          value={input}
          onChange={(e) => setInput(e.target.value)}
        />

        <button
          onClick={sendMessage}
          className="px-5 py-2 bg-blue-600 text-white rounded-xl hover:bg-blue-700"
        >
          Send
        </button>
      </div>
    </div>
  );
}
