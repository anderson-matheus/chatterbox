// Shown while waiting for the assistant (before the first streamed token).
export default function TypingIndicator() {
  return (
    <div className="bubble-row left" data-testid="typing-indicator">
      <div className="bubble bubble-ai typing">
        <span className="dot" />
        <span className="dot" />
        <span className="dot" />
      </div>
    </div>
  )
}
