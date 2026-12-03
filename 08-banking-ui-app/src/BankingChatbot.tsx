
import React, { useState, useRef, useEffect } from "react";
import "./BankingChatbot.css";

const API_URL = "http://localhost:6001/banking/chatbot";
const APPROVAL_API_URL = "http://localhost:6001/banking/approval";

interface ChatMessage {
  role: "user" | "assistant";
  content: string;
  error?: boolean;
}

interface TransferDetails {
  beneficiary_name?: string;
  beneficiary_account?: string;
  amount?: string | number;
  [key: string]: unknown;
}

interface InterruptData {
  type?: string;
  message?: string;
  transfer_details?: TransferDetails;
}

interface PendingApproval {
  threadId: string;
  details: TransferDetails;
  message: string;
}

interface ChatApiResponse {
  status?: string;
  thread_id?: string;
  interrupt_data?: InterruptData;
  __interrupt__?: Array<{
    value: InterruptData;
  }>;
  interrupts?: Array<{
    value: InterruptData;
  }>;
  response?: unknown;
  message?: unknown;
  answer?: unknown;
  result?: unknown;
}

interface ApprovalApiResponse {
  status?: string;
  response?: unknown;
  message?: unknown;
  result?: unknown;
}

export default function BankingChatbot(): React.JSX.Element {

  const [messages, setMessages] = useState<ChatMessage[]>([
    {
      role: "assistant",
      content:
        "Hello! 👋 I'm your personal banking assistant. Ask me anything about your account related queries."
    }
  ]);

  const [prompt, setPrompt] = useState<string>("");
  const [loading, setLoading] = useState<boolean>(false);
  const [approvalLoading, setApprovalLoading] =
    useState<boolean>(false);

  const [pendingApproval, setPendingApproval] =
    useState<PendingApproval | null>(null);

  const chatEndRef = useRef<HTMLDivElement | null>(null);

  // ------------------------------------------------
  // Auto scroll
  // ------------------------------------------------

  useEffect(() => {
    chatEndRef.current?.scrollIntoView({
      behavior: "smooth"
    });
  }, [messages, loading, pendingApproval]);

  // ------------------------------------------------
  // Authorization headers
  // ------------------------------------------------

  const getHeaders = (): HeadersInit => {

    const token = localStorage.getItem("token");

    return {
      "Content-Type": "application/json",
      ...(token
        ? { Authorization: `Bearer ${token}` }
        : {})
    };
  };

  // ------------------------------------------------
  // Convert API response to readable text
  // ------------------------------------------------

  const getResponseText = (answer: unknown): string => {

    if (typeof answer === "string") {
      return answer;
    }

    if (answer === undefined || answer === null) {
      return "The server returned an empty response.";
    }

    return JSON.stringify(answer, null, 2);
  };

  // ------------------------------------------------
  // Add assistant message
  // ------------------------------------------------

  const addAssistantMessage = (
    content: string,
    error = false
  ): void => {

    setMessages((prev) => [
      ...prev,
      {
        role: "assistant",
        content,
        error
      }
    ]);
  };

  // ------------------------------------------------
  // Extract LangGraph interrupt payload
  // ------------------------------------------------

  const extractInterrupt = (
    data: ChatApiResponse
  ): InterruptData | null => {

    if (data.interrupt_data) {
      return data.interrupt_data;
    }

    if (data.__interrupt__?.length) {
      return data.__interrupt__[0].value;
    }

    if (data.interrupts?.length) {
      return data.interrupts[0].value;
    }

    return null;
  };

  // ------------------------------------------------
  // Send user message
  // ------------------------------------------------

  const sendMessage = async (): Promise<void> => {

    const question = prompt.trim();

    if (
      !question ||
      loading ||
      approvalLoading ||
      pendingApproval
    ) {
      return;
    }

    setMessages((prev) => [
      ...prev,
      {
        role: "user",
        content: question
      }
    ]);

    setPrompt("");
    setLoading(true);

    try {

      const response = await fetch(API_URL, {
        method: "POST",
        headers: getHeaders(),
        body: JSON.stringify({
          message: question
        }),
        credentials: "include"
      });

      if (!response.ok) {
        throw new Error(`Server error: ${response.status}`);
      }

      const data: ChatApiResponse = await response.json();
      console.log('Server full response: ',data)
      // Check whether LangGraph requires human approval

      if (data.status === "PENDING_APPROVAL") {

        const interruptData = extractInterrupt(data);

        if (!interruptData) {
          throw new Error(
            "Approval is pending, but interrupt details are missing."
          );
        }

        if (!data.thread_id) {
          throw new Error(
            "Thread ID is missing from the approval response."
          );
        }

        setPendingApproval({
          threadId: data.thread_id,
          details: interruptData.transfer_details || {},
          message:
            interruptData.message ||
            "Please review and approve this transaction."
        });

        addAssistantMessage(
          "⚠️ This operation requires your approval before execution."
        );

      } else {

        const answer =
          data.response ??
          data.message ??
          data.answer ??
          data.result;

        addAssistantMessage(getResponseText(answer));

      }

    } catch (error: unknown) {

      const errorMessage =
        error instanceof Error
          ? error.message
          : "An unexpected error occurred.";

      addAssistantMessage(
        `Sorry, something went wrong: ${errorMessage}. Please check whether your API server is running.`,
        true
      );

    } finally {

      setLoading(false);

    }
  };

  // ------------------------------------------------
  // Human approval / rejection
  // ------------------------------------------------

  const handleApproval = async (
    approved: boolean
  ): Promise<void> => {

    if (!pendingApproval || approvalLoading) {
      return;
    }

    setApprovalLoading(true);

    try {

      const response = await fetch(APPROVAL_API_URL, {
        method: "POST",
        headers: getHeaders(),
        body: JSON.stringify({
          thread_id: pendingApproval.threadId,
          approved: approved
        }),
        credentials: "include"
      });

      if (!response.ok) {
        throw new Error(
          `Approval API error: ${response.status}`
        );
      }

      const data: ApprovalApiResponse =
        await response.json();

      const answer =
        data.response ??
        data.message ??
        data.result;

      // Clear approval card only after backend responds successfully

      setPendingApproval(null);

      if (approved) {

        addAssistantMessage(
          "✅ Approval submitted successfully.\n\n" +
          getResponseText(
            answer ?? "The operation has been processed."
          )
        );

      } else {

        addAssistantMessage(
          "❌ Transaction rejected. The sensitive tool was not authorized to execute.\n\n" +
          getResponseText(
            answer ?? "The operation was cancelled."
          )
        );

      }

    } catch (error: unknown) {

      const errorMessage =
        error instanceof Error
          ? error.message
          : "An unexpected error occurred.";

      addAssistantMessage(
        `Unable to process your decision: ${errorMessage}. You can retry.`,
        true
      );

    } finally {

      setApprovalLoading(false);

    }
  };

  // ------------------------------------------------
  // Keyboard handling
  // ------------------------------------------------

  const handleKeyDown = (
    e: React.KeyboardEvent<HTMLTextAreaElement>
  ): void => {

    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      void sendMessage();
    }
  };

  // ------------------------------------------------
  // Suggested questions
  // ------------------------------------------------

  const suggestions: string[] = [
    "What is my account balance",
    "What is the last transaction I made",
    "What is my chequebook request status?",
    "How much total amount debited from my account this month?"
  ];

  // ------------------------------------------------
  // UI
  // ------------------------------------------------

  return (

    <div className="banking-app">

      <aside className="banking-sidebar">

        <div className="brand">
          <span className="brand-icon">₹</span>
          <span>Banking AI</span>
        </div>

        <div className="sidebar-section">

          <p className="sidebar-label">YOUR ASSISTANT</p>

          <div className="sidebar-item active">
            <span>💬</span> Banking Chat
          </div>

        </div>

        <div className="sidebar-bottom">

          <div className="profile">

            <div className="avatar">U</div>

            <div>
              <strong>My Account</strong>
              <small>Personal Finance</small>
            </div>

          </div>

        </div>

      </aside>

      <main className="chat-main">

        <header className="chat-header">

          <div>
            <h2>Personal Banking Assistant</h2>
            <p>Ask questions about your account</p>
          </div>

          <div className="status">
            <span className="status-dot"></span>
            AI Assistant
          </div>

        </header>

        <section className="chat-messages">

          {messages.length === 1 && (
            <div className="welcome">

              <div className="welcome-icon">💰</div>

              <h1>Take control of your bank account.</h1>

              <p>
                Ask me questions about your bank transactions, and savings.
              </p>

              <div className="suggestions">

                {suggestions.map((item) => (

                  <button
                    key={item}
                    onClick={() => setPrompt(item)}
                  >
                    {item} <span>→</span>
                  </button>

                ))}

              </div>

            </div>
          )}

          <div className="message-list">

            {messages.map((message, index) => (

              <div
                key={index}
                className={`message-row ${message.role}`}
              >

                {message.role === "assistant" && (
                  <div className="message-avatar">₹</div>
                )}

                <div
                  className={`message-bubble ${
                    message.error ? "error" : ""
                  }`}
                >

                  <div className="message-author">

                    {message.role === "user"
                      ? "You"
                      : "Banking Assistant"}

                  </div>

                  <div className="message-content">
                    {message.content}
                  </div>

                </div>

                {message.role === "user" && (
                  <div className="user-avatar">U</div>
                )}

              </div>

            ))}

            {/* Human approval card */}

            {pendingApproval && (

              <div className="message-row assistant">

                <div className="message-avatar">₹</div>

                <div className="message-bubble approval-card">

                  <div className="message-author">
                    Human Approval Required
                  </div>

                  <h3>⚠️ Sensitive Operation</h3>

                  <p>{pendingApproval.message}</p>

                  <p className="approval-warning">
                    Please verify the transaction before proceeding.
                  </p>

                  <div className="approval-actions">

                    <button
                      className="approve-button"
                      onClick={() => void handleApproval(true)}
                      disabled={approvalLoading}
                    >
                      {approvalLoading
                        ? "Processing..."
                        : "✓ Approve"}
                    </button>

                    <button
                      className="reject-button"
                      onClick={() => void handleApproval(false)}
                      disabled={approvalLoading}
                    >
                      {approvalLoading
                        ? "Processing..."
                        : "✕ Reject"}
                    </button>

                  </div>

                </div>

              </div>

            )}

            {loading && (

              <div className="message-row assistant">

                <div className="message-avatar">₹</div>

                <div className="message-bubble">

                  <div className="message-author">
                    Banking Assistant
                  </div>

                  <div className="typing">
                    <span></span>
                    <span></span>
                    <span></span>
                  </div>

                </div>

              </div>

            )}

            <div ref={chatEndRef} />

          </div>

        </section>

        <footer className="chat-footer">

          <div className="input-container">

            <textarea
              value={prompt}
              onChange={(e) => setPrompt(e.target.value)}
              onKeyDown={handleKeyDown}
              placeholder={
                pendingApproval
                  ? "Please complete the pending approval first..."
                  : "Ask anything about your bank account..."
              }
              rows={1}
              disabled={
                loading ||
                approvalLoading ||
                !!pendingApproval
              }
            />

            <button
              className="send-button"
              onClick={() => void sendMessage()}
              disabled={
                !prompt.trim() ||
                loading ||
                approvalLoading ||
                !!pendingApproval
              }
              aria-label="Send message"
            >
              ↑
            </button>

          </div>

          <p className="footer-hint">
            Press Enter to send · Shift + Enter for a new line
          </p>

        </footer>

      </main>

    </div>

  );
}
