import { useState, useEffect } from "react";
import { useNavigate } from "react-router-dom";

export default function ChatPage() {
  const [messages, setMessages] = useState([]);
  const [input, setInput] = useState("");
  const [userData, setUserData] = useState({ userId: null, sessionId: null });
  const [isFinished, setIsFinished] = useState(false);
  const navigate = useNavigate();

  // Start the chat when component mounts
  useEffect(() => {
    startChat();
  }, []);

  const startChat = async () => {
    try {
      console.log("Starting chat session...");
      const response = await fetch("http://localhost:5000/start_chat", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
      });
      
      if (!response.ok) {
        throw new Error(`HTTP error! status: ${response.status}`);
      }
      
      const data = await response.json();
      console.log("Chat started:", data);
      
      setUserData({ 
        userId: data.user_id, 
        sessionId: data.session_id 
      });
      
      // Add the first question to messages
      const firstMessage = { sender: "bot", text: data.first_question };
      setMessages([firstMessage]);
      
    } catch (error) {
      console.error("Error starting chat:", error);
      // Add error message to chat
      setMessages([{ 
        sender: "bot", 
        text: "Sorry, I couldn't connect to the server. Please make sure the Flask server is running on port 5000." 
      }]);
    }
  };

  const sendMsg = async () => {
    if (input.trim() === "" || !userData.userId) return;

    // Add user message
    const userMessage = { sender: "user", text: input };
    setMessages(prev => [...prev, userMessage]);
    const userInput = input;
    setInput("");

    try {
      console.log("Sending answer:", userInput);
      
      // Send answer to backend
      const response = await fetch("http://localhost:5000/answer", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          user_id: userData.userId,
          user_answer: userInput
        })
      });

      if (!response.ok) {
        throw new Error(`HTTP error! status: ${response.status}`);
      }

      const data = await response.json();
      console.log("Server response:", data);

      if (data.finished) {
        // Chat completed
        setIsFinished(true);
        const completionMessage = { 
          sender: "bot", 
          text: "Thank you! Analyzing your personality... 🎭" 
        };
        setMessages(prev => [...prev, completionMessage]);
        
        // Navigate to profile after a delay
        setTimeout(() => {
          navigate(`/profile/${userData.userId}`);
        }, 2000);
        
      } else {
        // Add next question
        const botMessage = { sender: "bot", text: data.next_question };
        setMessages(prev => [...prev, botMessage]);
      }
    } catch (error) {
      console.error("Error sending message:", error);
      const errorMessage = { 
        sender: "bot", 
        text: "Sorry, there was an error processing your answer. Please try again." 
      };
      setMessages(prev => [...prev, errorMessage]);
    }
  };

  const handleKeyPress = (e) => {
    if (e.key === 'Enter') {
      sendMsg();
    }
  };

  return (
    <div style={{ 
      padding: 20, 
      maxWidth: 600, 
      margin: '0 auto',
      height: '100vh',
      display: 'flex',
      flexDirection: 'column'
    }}>
      <h2 style={{ textAlign: 'center', color: '#333' }}>Personality Assessment</h2>

      {/* Chat Messages */}
      <div style={{
        flex: 1,
        border: "1px solid #ddd",
        overflowY: "auto",
        padding: 15,
        marginBottom: 20,
        borderRadius: 10,
        backgroundColor: '#f9f9f9'
      }}>
        {messages.map((m, i) => (
          <div key={i} style={{
            marginBottom: 15,
            textAlign: m.sender === "user" ? "right" : "left"
          }}>
            <div style={{
              background: m.sender === "user" ? "#007bff" : "#e9ecef",
              color: m.sender === "user" ? "white" : "black",
              padding: "10px 15px",
              borderRadius: 15,
              display: 'inline-block',
              maxWidth: '80%',
              textAlign: 'left'
            }}>
              {m.text}
            </div>
          </div>
        ))}
        
        {isFinished && (
          <div style={{ 
            textAlign: 'center', 
            color: 'green', 
            fontWeight: 'bold',
            padding: 10
          }}>
            Assessment complete! Redirecting to your profile...
          </div>
        )}
      </div>

      {/* Input Area */}
      {!isFinished && (
        <div style={{ display: 'flex', gap: 10 }}>
          <input
            value={input}
            onChange={e => setInput(e.target.value)}
            onKeyPress={handleKeyPress}
            placeholder="Type your answer here..."
            style={{ 
              flex: 1,
              padding: 12,
              borderRadius: 25,
              border: '2px solid #ddd',
              fontSize: 16,
              outline: 'none'
            }}
            disabled={!userData.userId}
          />

          <button 
            onClick={sendMsg} 
            disabled={!userData.userId || input.trim() === ""}
            style={{ 
              padding: '12px 24px',
              backgroundColor: userData.userId ? '#007bff' : '#ccc',
              color: 'white',
              border: 'none',
              borderRadius: 25,
              cursor: userData.userId ? 'pointer' : 'not-allowed',
              fontSize: 16,
              fontWeight: 'bold'
            }}
          >
            Send
          </button>
        </div>
      )}
    </div>
  );
}