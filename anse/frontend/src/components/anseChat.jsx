import { useState, useRef, useEffect } from "react";
import Sidebar from "./sidebar";
import { Send, Loader2 } from "lucide-react";
import { apiFetch } from "../api";

export default function AnseChat() {
  const [open, setOpen] = useState(false);

  function getCurrentTime() {
    return new Date().toLocaleTimeString([], {
      hour: "2-digit",
      minute: "2-digit",
    });
  }

  const [messages, setMessages] = useState([
    {
      text: "Hello! I'm ANSE AI, your study assistant. How can I help you today?",
      sender: "bot",
      time: getCurrentTime(),
    },
  ]);

  const [input, setInput] = useState("");
  const [isLoading, setIsLoading] = useState(false);
  const bottomRef = useRef(null);
  const textareaRef = useRef(null);

  // Phones (< 768px, Tailwind's md) get a shorter placeholder so it fits on one line
  const [isPhone, setIsPhone] = useState(
    () => window.matchMedia("(max-width: 767px)").matches
  );
  useEffect(() => {
    const mq = window.matchMedia("(max-width: 767px)");
    const onChange = (e) => setIsPhone(e.matches);
    mq.addEventListener("change", onChange);
    return () => mq.removeEventListener("change", onChange);
  }, []);

  /**
   * Converts the chat message history into the format expected by the
   * Django backend (which forwards it to Gemini for multi-turn context).
   */
  function buildHistory() {
    // Skip the initial greeting message (index 0) as it's not from the API
    return messages.slice(1).map((msg) => ({
      role: msg.sender === "bot" ? "model" : "user",
      text: msg.text,
    }));
  }

  async function handleSend() {
    if (!input.trim() || isLoading) return;

    const userMessage = {
      text: input,
      sender: "user",
      time: getCurrentTime(),
    };

    setMessages((prev) => [...prev, userMessage]);
    const currentInput = input;
    setInput("");
    setIsLoading(true);

    if (textareaRef.current) {
      textareaRef.current.style.height = "auto";
    }

    try {
      const response = await apiFetch("/api/chat/", {
        method: "POST",
        body: JSON.stringify({
          message: currentInput,
          history: buildHistory(),
        }),
      });

      const data = await response.json();

      if (response.ok && data.reply) {
        const botReply = {
          text: data.reply,
          sender: "bot",
          time: getCurrentTime(),
        };
        setMessages((prev) => [...prev, botReply]);
      } else {
        const errorReply = {
          text: `Sorry, I encountered an error: ${data.error || data.detail || "Unknown error"}. Please try again.`,
          sender: "bot",
          time: getCurrentTime(),
        };
        setMessages((prev) => [...prev, errorReply]);
      }
    } catch {
      const errorReply = {
        text: "Sorry, I couldn't connect to the server. Please try again in a minute.",
        sender: "bot",
        time: getCurrentTime(),
      };
      setMessages((prev) => [...prev, errorReply]);
    } finally {
      setIsLoading(false);
    }
  }

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages]);

  return (
    <div className="flex h-dvh">
      {/* SIDEBAR */}
      <Sidebar open={open} setOpen={setOpen} />

      {/* MAIN */}
      <div className="flex flex-col flex-1 min-w-0 bg-[#ccd5ae]">
        {/* HEADER */}
        <div className="flex items-center gap-3 p-4 border-b bg-[#e9edc9] border-[#a3b18a] select-none">
          <div className="w-10 h-10 flex items-center justify-center bg-[#588157] text-white rounded-lg">
            🤖
          </div>
          <div>
            <h1 className="font-bold text-[#344E41]">ANSE AI</h1>
            <p className="text-sm text-[#3A5A40]">
              Your intelligent study companion
            </p>
          </div>
        </div>

        {/* CHAT AREA */}
        <div className="flex-1 overflow-y-auto px-3 sm:px-8 md:px-16 lg:px-32 xl:px-70 py-4 md:py-6 space-y-4">
          {messages.map((msg, index) => (
            <div key={index}>
              {/* BOT MESSAGE */}
              {msg.sender === "bot" && (
                <div className="flex items-end gap-2 md:gap-3">
                  <div className="w-9 h-9 flex items-center justify-center bg-[#588157] text-white rounded-full shrink-0">
                    🤖
                  </div>

                  <div className="flex flex-col max-w-[80%] md:max-w-[70%]">
                    <div className="bg-white text-gray-800 px-4 py-4 rounded-2xl shadow-lg break-words leading-snug whitespace-pre-wrap">
                      {msg.text}
                    </div>

                    <p className="text-xs text-[#3A5A40] mt-1">
                      {msg.time}
                    </p>
                  </div>
                </div>
              )}

              {/* USER MESSAGE */}
              {msg.sender === "user" && (
                <div className="flex justify-end items-end gap-2 md:gap-3">
                  <div className="flex flex-col items-end max-w-[80%] md:max-w-[70%]">
                    <div className="bg-[#588157] text-white px-4 py-4 rounded-2xl shadow-md break-words leading-snug">
                      {msg.text}
                    </div>

                    <p className="text-xs text-[#3A5A40] mt-1">
                      {msg.time}
                    </p>
                  </div>

                  <div className="w-9 h-9 flex items-center justify-center bg-[#a3b18a] text-gray-700 rounded-full shrink-0">
                    👤
                  </div>
                </div>
              )}
            </div>
          ))}

          {/* TYPING INDICATOR */}
          {isLoading && (
            <div className="flex items-end gap-3">
              <div className="w-9 h-9 flex items-center justify-center bg-[#588157] text-white rounded-full shrink-0">
                🤖
              </div>
              <div className="bg-white text-gray-500 px-4 py-4 rounded-2xl shadow-lg flex items-center gap-2">
                <Loader2 size={16} className="animate-spin" />
                <span>ANSE is thinking...</span>
              </div>
            </div>
          )}

          <div ref={bottomRef} />
        </div>

        {/* USER INPUT */}
        <div className="px-3 sm:px-8 md:px-16 lg:px-32 xl:px-70 py-3 md:py-6 border-t bg-[#E9EDC9] border-[#a3b18a] flex items-center gap-2 md:gap-3">
          <textarea
            ref={textareaRef}
            rows={1}
            value={input}
            onChange={(e) => {
              setInput(e.target.value);
              e.target.style.height = "auto";
              e.target.style.height = e.target.scrollHeight + "px";
            }}
            placeholder={isPhone ? "Ask ANSE anything..." : "Ask ANSE anything about your studies..."}
            className="flex-1 min-w-0 px-4 py-3 md:px-6 md:py-6 rounded-xl bg-white outline-none resize-none max-h-40 overflow-y-auto leading-relaxed box-border"
            onKeyDown={(e) => {
              if (e.key === "Enter" && !e.shiftKey) {
                e.preventDefault();
                handleSend();
              }
            }}
            disabled={isLoading}
          />

          <button
            onClick={handleSend}
            disabled={isLoading}
            className="shrink-0 bg-[#588157] hover:bg-[#137547] text-white p-3 rounded-lg disabled:opacity-50 disabled:cursor-not-allowed"
          >
            {isLoading ? (
              <Loader2 size={18} className="animate-spin" />
            ) : (
              <Send size={18} />
            )}
          </button>
        </div>
      </div>
    </div>
  );
}