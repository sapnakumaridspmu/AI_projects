
const chatMessages = document.querySelector(".chat-messages");
const input = document.querySelector(".input-box input");
const sendBtn = document.querySelector(".send-btn");
const newChatBtn = document.querySelector(".new-chat");
const chatList = document.querySelector(".chat-list");

// Initial welcome screen
const welcomeScreen = chatMessages.innerHTML;

// Storage
const STORAGE_KEY = "sapna_ai_chats";

let chats = [];

try {
    chats = JSON.parse(localStorage.getItem(STORAGE_KEY)) || [];
} catch (error) {
    chats = [];
}

let activeChatId = null;
let isSending = false;

// Save chats
function saveChats() {
    try {
        localStorage.setItem(STORAGE_KEY, JSON.stringify(chats));
    } catch (error) {
        console.error("Unable to save chats:", error);
    }
}

// Get active chat
function getActiveChat() {
    return chats.find(chat => chat.id === activeChatId);
}

// Create new chat
function createNewChat() {

    const chat = {
        id: crypto.randomUUID(),
        title: "New Chat",
        messages: [],
        createdAt: Date.now()
    };

    chats.unshift(chat);

    activeChatId = chat.id;

    saveChats();
    renderChat();
    renderChatHistory();

    input.value = "";
}

// Render chat history
function renderChatHistory() {

    chatList.innerHTML = "";

    chats.forEach(chat => {

        const item = document.createElement("div");
        item.className = "chat-history-item";

        if (chat.id === activeChatId) {
            item.classList.add("active");
        }

        const title = document.createElement("button");
        title.className = "chat-title";
        title.textContent = chat.title;

        const deleteBtn = document.createElement("button");
        deleteBtn.className = "delete-chat";
        deleteBtn.textContent = "×";
        deleteBtn.title = "Delete chat";

        item.appendChild(title);
        item.appendChild(deleteBtn);

        chatList.appendChild(item);

        title.addEventListener("click", () => {
            if (isSending) return;

            activeChatId = chat.id;
            input.value = "";

            renderChat();
            renderChatHistory();
        });

        deleteBtn.addEventListener("click", () => {

            if (isSending) return;

            chats = chats.filter(c => c.id !== chat.id);

            if (activeChatId === chat.id) {
                activeChatId = chats.length ? chats[0].id : null;
                renderChat();
            }

            saveChats();
            renderChatHistory();
        });
    });
}

// Create a message element
function createMessageElement(message, sender) {

    const div = document.createElement("div");

    div.classList.add("message", sender);

    if (sender === "user") {
        div.textContent = message;
    } else {
        div.innerHTML = DOMPurify.sanitize(
            marked.parse(message)
        );
    }

    return div;
}

// Render conversation
function renderChat() {

    chatMessages.innerHTML = "";

    const chat = getActiveChat();

    if (!chat || chat.messages.length === 0) {
        chatMessages.innerHTML = welcomeScreen;
        return;
    }

    chat.messages.forEach(message => {

        const element = createMessageElement(
            message.content,
            message.sender
        );

        chatMessages.appendChild(element);
    });

    chatMessages.scrollTop = chatMessages.scrollHeight;
}

// Add message to storage
function addToChat(sender, content) {

    const chat = getActiveChat();

    if (!chat) return;

    chat.messages.push({
        sender,
        content
    });

    saveChats();
}

// Send message with streaming
async function sendMessage() {

    const message = input.value.trim();

    if (!message || isSending) return;

    if (!activeChatId) {
        createNewChat();
    }

    const chat = getActiveChat();

    if (!chat) return;

    isSending = true;
    sendBtn.disabled = true;

    // Set chat title from first question
    if (chat.messages.length === 0) {
        chat.title = message.length > 30
            ? message.substring(0, 30) + "..."
            : message;
    }

    // Save user message
    addToChat("user", message);

    input.value = "";

    renderChat();
    renderChatHistory();

    // Loading message
    const loadingMessage = document.createElement("div");

    loadingMessage.className = "message ai";
    loadingMessage.textContent = "Thinking...";

    chatMessages.appendChild(loadingMessage);

    let fullResponse = "";

    try {

        const response = await fetch(
            "http://127.0.0.1:8000/chat",
            {
                method: "POST",
                headers: {
                    "Content-Type": "application/json"
                },
                body: JSON.stringify({
                    question: message
                })
            }
        );

        if (!response.ok) {
            throw new Error("API request failed");
        }

        if (!response.body) {
            throw new Error("Streaming is not supported");
        }

        const reader = response.body.getReader();
        const decoder = new TextDecoder("utf-8");

        loadingMessage.textContent = "";

        while (true) {

            const { done, value } = await reader.read();

            if (done) break;

            fullResponse += decoder.decode(value, {
                stream: true
            });

            loadingMessage.innerHTML = DOMPurify.sanitize(
                marked.parse(fullResponse)
            );

            chatMessages.scrollTop = chatMessages.scrollHeight;
        }

        // Remaining stream data
        fullResponse += decoder.decode();

        if (!fullResponse.trim()) {
            throw new Error("Empty AI response");
        }

        // Final Markdown rendering
        loadingMessage.innerHTML = DOMPurify.sanitize(
            marked.parse(fullResponse)
        );

        // Save AI response
        addToChat("ai", fullResponse);

    } catch (error) {

        console.error("Chat error:", error);

        const errorMessage =
            "Sorry, something went wrong. Please try again.";

        loadingMessage.textContent = errorMessage;

        addToChat("ai", errorMessage);

    } finally {

        isSending = false;
        sendBtn.disabled = false;

        chatMessages.scrollTop = chatMessages.scrollHeight;

        renderChatHistory();
    }
}

// New Chat button
newChatBtn.addEventListener("click", () => {

    if (isSending) return;

    createNewChat();
});

// Send button
sendBtn.addEventListener("click", sendMessage);

// Enter key
input.addEventListener("keydown", event => {

    if (event.key === "Enter") {
        sendMessage();
    }
});

// Suggested questions
chatMessages.addEventListener("click", event => {

    const button = event.target.closest(".suggestions button");

    if (!button || isSending) return;

    input.value = button.textContent.trim();

    sendMessage();
});

// Initialize application
function initializeChat() {

    if (chats.length > 0) {

        activeChatId = chats[0].id;

    } else {

        createNewChat();

        return;
    }

    renderChat();
    renderChatHistory();
}

initializeChat();
