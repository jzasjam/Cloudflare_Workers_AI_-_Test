
document.addEventListener("DOMContentLoaded", () => {
    // HTML elements
    const chatForm = document.getElementById("chat-form");
    const messageInput = document.getElementById("message");
    const sendButton = document.getElementById("send-button");
    const chatMessages = document.getElementById("chat-messages");
    const resetButton = document.getElementById("reset-chat");
    const currentModeLabel = document.getElementById("current-mode-label");

    const functionsModeButton = document.getElementById("functions-mode");
    const sqlModeButton = document.getElementById("sql-mode");

    const exampleButtons = document.querySelectorAll(".example-question");

    // Current agent mode
    let currentMode = "functions";
    let isWaiting = false;

    // Switch between the two agent modes
    function setMode(mode) {
        if (isWaiting) {
            return;
        }

        currentMode = mode;

        functionsModeButton.classList.toggle(
            "active",
            mode === "functions"
        );

        sqlModeButton.classList.toggle(
            "active",
            mode === "sql"
        );

        currentModeLabel.textContent = "Mode: " + (mode === "functions" ? "Predefined Database Functions" : "Generative SQL");

        // Hide / Show mode-check icon
        const functionsModeCheck = document.getElementById("functions-mode-check");
        const sqlModeCheck = document.getElementById("sql-mode-check");

        functionsModeCheck.style.display = mode === "functions" ? "inline" : "none";
        sqlModeCheck.style.display = mode === "sql" ? "inline" : "none";

    }

    functionsModeButton.addEventListener("click", () => {
        setMode("functions");
    });

    sqlModeButton.addEventListener("click", () => {
        setMode("sql");
    });

    // Add a message to the chat window
    function addMessage(text, role) {
        const messageElement = document.createElement("div");
        messageElement.classList.add("message", `${role}-message`);

        const avatar = document.createElement("div");
        avatar.classList.add("message-avatar");
        avatar.textContent = role === "user" ? "You" : "AI";

        const content = document.createElement("div");
        content.classList.add("message-content");

        const label = document.createElement("div");
        label.classList.add("message-label");
        label.textContent = role === "user" ? "You" : "Gemma";

        const bubble = document.createElement("div");
        bubble.classList.add("message-bubble");
        bubble.textContent = text;
        // Display Agent Mode in small beneath bubble text
        if (role === "assistant") {
            const modeInfo = document.createElement("div");
            modeInfo.classList.add("message-mode-info");
            modeInfo.innerHTML = `<span class="mode-info-text">Using: ${currentMode === "functions" ? "Predefined Database Functions" : "Generative SQL"}</span>`;
            bubble.appendChild(modeInfo);
        }

        content.appendChild(label);
        content.appendChild(bubble);

        messageElement.appendChild(avatar);
        messageElement.appendChild(content);

        chatMessages.appendChild(messageElement);

        // Scroll to the newest message
        chatMessages.scrollTop = chatMessages.scrollHeight;

        return messageElement;
    }

    // Enable or disable the input while waiting for Gemma
    function setWaiting(waiting) {
        isWaiting = waiting;
        sendButton.disabled = waiting;
        messageInput.disabled = waiting;

        sendButton.textContent = waiting ? "Sending..." : "Send";
    }

    // Send a question to Flask
    async function sendMessage(message) {
        if (isWaiting || !message.trim()) {
            return;
        }

        // Display the user's question
        addMessage(message, "user");

        // Clear the input
        messageInput.value = "";

        // Show loading message
        const loadingMessage = addMessage(
            "Gemma is thinking...",
            "assistant"
        );

        const loadingBubble =
            loadingMessage.querySelector(".message-bubble");

        loadingBubble.classList.add("loading-bubble");

        setWaiting(true);

        try {
            const response = await fetch("/chat", {
                method: "POST",
                headers: {
                    "Content-Type": "application/json"
                },
                body: JSON.stringify({
                    message: message,
                    mode: currentMode
                })
            });

            const data = await response.json();

            if (!response.ok) {
                throw new Error(
                    data.error || "The server returned an error."
                );
            }

            // Display Agent Mode in small beneath the answer
            const modeInfo = document.createElement("div");
            modeInfo.classList.add("message-mode-info");
            modeInfo.innerHTML = `<span class="mode-info-text">Generated with: ${currentMode === "functions" ? "Predefined DatabaseFunctions" : "Generative SQL"}</span>`;

            // Replace loading message with Gemma's answer
            loadingBubble.classList.remove("loading-bubble");
            loadingBubble.textContent = data.answer || "No answer received.";
            loadingBubble.appendChild(modeInfo);

        } catch (error) {
            console.error("Chat error:", error);

            loadingBubble.classList.remove("loading-bubble");
            loadingBubble.textContent =
                "Sorry, something went wrong: " + error.message;

        } finally {
            setWaiting(false);
            chatMessages.scrollTop = chatMessages.scrollHeight;
            messageInput.focus();
        }
    }

    // Handle the chat form
    chatForm.addEventListener("submit", (event) => {
        event.preventDefault();

        const message = messageInput.value.trim();

        if (message) {
            sendMessage(message);
        }
    });

    // Handle example question buttons
    exampleButtons.forEach((button) => {
        button.addEventListener("click", () => {
            messageInput.value = button.dataset.question || "";
            messageInput.focus();
        });
    });

    // Start a new conversation
    resetButton.addEventListener("click", async () => {
        if (isWaiting) {
            return;
        }

        resetButton.disabled = true;

        try {
            const response = await fetch("/reset", {
                method: "POST"
            });

            const data = await response.json();

            if (!response.ok) {
                throw new Error(
                    data.error || "Could not reset the conversation."
                );
            }

            // Clear existing messages
            chatMessages.innerHTML = "";

            // Restore welcome message
            addMessage(
                "Hello! I'm your University AI Assistant. " +
                "Ask me questions about courses, modules, tutors and assessments.",
                "assistant"
            );

            messageInput.value = "";
            setMode("functions");

        } catch (error) {
            console.error("Reset error:", error);
            addMessage(
                "Could not reset the conversation: " + error.message,
                "assistant"
            );

        } finally {
            resetButton.disabled = false;
        }
    });

    // Enter sends; Shift + Enter adds a new line
    messageInput.addEventListener("keydown", (event) => {
        if (event.key === "Enter" && !event.shiftKey) {
            event.preventDefault();
            chatForm.requestSubmit();
        }
    });

    // Initialise the interface
    setMode("functions");
});
