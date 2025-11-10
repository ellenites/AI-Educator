// static/chat.js - handles frontend interactions for chat (with streaming)

document.addEventListener("DOMContentLoaded", () => {
    const messageInput = document.getElementById("message");
    const sendBtn = document.getElementById("send-btn");
    const historyDiv = document.getElementById("history");
    const featureBtns = document.querySelectorAll(".feature-btn");

    let currentMode = "chat";

    // --- Helper Functions ---
    function escapeHtml(unsafe) {
        return unsafe.replaceAll('&', '&amp;').replaceAll('<', '&lt;').replaceAll('>', '&gt;').replaceAll('"', '&quot;').replaceAll("'", '&#039;');
    }

    function appendMessage(role, content = "") {
        // Clear the "empty chat" placeholder if it exists
        const emptyState = historyDiv.querySelector(".empty-chat");
        if (emptyState) emptyState.remove();

        const msgDiv = document.createElement("div");
        msgDiv.classList.add("msg", role);

        const avatarDiv = document.createElement("div");
        avatarDiv.classList.add("avatar");
        avatarDiv.textContent = role === 'user' ? 'You' : 'M'; // Simple avatar text

        const bubbleDiv = document.createElement("div");
        bubbleDiv.classList.add("bubble");
        bubbleDiv.textContent = content;

        if (role === 'assistant' && content === "") {
            // This is a placeholder for the typing indicator/streaming response
            bubbleDiv.innerHTML = '<div class="msg assistant typing"><div class="dot"></div><div class="dot"></div><div class="dot"></div></div>';
            msgDiv.id = "streaming-response"; // Give it an ID to find it later
        }

        msgDiv.appendChild(avatarDiv);
        msgDiv.appendChild(bubbleDiv);
        historyDiv.appendChild(msgDiv);
        historyDiv.scrollTop = historyDiv.scrollHeight;
        return msgDiv; // Return the message element
    }

    // --- API Call ---
    async function sendMessage() {
        const text = messageInput.value.trim();
        if (!text) return;

        appendMessage("user", text);
        messageInput.value = "";
        messageInput.focus();

        const streamingBubble = appendMessage("assistant", "").querySelector(".bubble");
        streamingBubble.innerHTML = ""; // Clear typing indicator to start filling with text

        try {
            const response = await fetch("/api/chat", {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify({ message: text, mode: currentMode })
            });

            if (!response.ok) {
                streamingBubble.textContent = `Error: ${response.statusText}`;
                return;
            }

            const reader = response.body.getReader();
            const decoder = new TextDecoder();

            while (true) {
                const { value, done } = await reader.read();
                if (done) break;

                const chunk = decoder.decode(value, { stream: true });
                // Note: a more robust solution would handle markdown rendering here.
                streamingBubble.textContent += chunk;
                historyDiv.scrollTop = historyDiv.scrollHeight;
            }
        } catch (error) {
            streamingBubble.textContent = `Error: Could not connect to the server. ${error.message}`;
        }
    }

    // --- Event Listeners ---
    if (sendBtn) {
        sendBtn.addEventListener("click", sendMessage);
    }

    if (messageInput) {
        messageInput.addEventListener("keydown", (e) => {
            if (e.key === "Enter" && !e.shiftKey) {
                e.preventDefault();
                sendMessage();
            }
        });
    }

    // This makes the window.startMode function available globally
    window.startMode = function(mode) {
        currentMode = mode;
        featureBtns.forEach(btn => {
            // Basic check to add/remove active class
            if (btn.textContent.toLowerCase().includes(mode.split('_')[0])) {
                btn.classList.add("active");
            } else {
                btn.classList.remove("active");
            }
        });
        console.log("Mode switched to:", mode);
        // You might want to clear the chat history here if desired
        // historyDiv.innerHTML = '<div class="empty-chat">...</div>';
    };
});