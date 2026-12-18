import { Component, proxy, onWillStart, signal } from "@odoo/owl";
import { registry } from "@web/core/registry";
import { useService } from "@web/core/utils/hooks";

export class AIChatbot extends Component {

    static template = "ai_assistant.Chatbot";

    setup() {
        this.orm = useService("orm");

        this.chatBox = signal.ref();
        this.inputBox = signal.ref();

        this.state = proxy({
            messages: [],
            input: "",
            loading: false,
        });

        this.nextId = 1;

        onWillStart(async () => {
            const history = await this.orm.call(
                "ai.chat",
                "get_chat_history",
                []
            );

            for (const item of history) {
                this.addMessage("user", item.question);
                this.addMessage("ai", item.answer);
            }

            this.scrollBottom();
        });
    }

    addMessage(role, text) {
        this.state.messages.push({
            id: this.nextId++,
            role: role,
            text: text,
        });
    }

    scrollBottom() {
        setTimeout(() => {
            const box = this.chatBox();

            if (box) {
                box.scrollTop = box.scrollHeight;
            }
        }, 100);
    }

    async sendMessage() {
        const message = this.state.input.trim();

        if (!message || this.state.loading) {
            return;
        }

        this.addMessage("user", message);

        this.state.input = "";
        this.state.loading = true;

        this.scrollBottom();

        try {
            const result = await this.orm.call(
                "ai.chat",
                "send_message",
                [message]
            );

            this.addMessage("ai", result.answer);

        } catch (error) {
            this.addMessage(
                "ai",
                error.data?.message || "Không thể kết nối với AI."
            );

        } finally {
            this.state.loading = false;
            this.scrollBottom();
            this.inputBox()?.focus();
        }
    }

    onKeydown(event) {
        if (
            event.key === "Enter" &&
            !event.shiftKey &&
            !event.isComposing
        ) {
            event.preventDefault();
            this.sendMessage();
        }
    }

    clearChat() {
        if (!this.state.loading) {
            this.state.messages = [];
            this.state.input = "";
        }
    }
}

registry.category("actions").add(
    "ai_assistant.chatbot",
    AIChatbot
);