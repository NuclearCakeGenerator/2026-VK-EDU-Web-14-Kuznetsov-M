const answersSection = document.querySelector("[data-realtime-url]");

if (answersSection?.dataset.realtimeUrl && typeof Centrifuge === "function") {
    const answersList = document.querySelector("#answer-list");
    const notice = answersSection.querySelector("[data-new-answer]");
    let refreshController;

    const client = new Centrifuge(answersSection.dataset.realtimeUrl, {
        getToken: async () => {
            const response = await fetch(answersSection.dataset.tokenUrl);
            if (!response.ok) throw new Error("Не удалось получить токен подключения.");
            return (await response.json()).token;
        },
    });
    const subscription = client.newSubscription(answersSection.dataset.channel);
    subscription.on("publication", async ({ data }) => {
        if (answersSection.dataset.page !== "1") {
            notice.hidden = false;
            return;
        }
        const answerId = String(data.answer_id);
        if (!/^\d+$/.test(answerId) || document.getElementById(`answer-${answerId}`)) return;
        const url = new URL(answersSection.dataset.fragmentUrl, window.location.href);
        url.searchParams.set("new_answer", answerId);

        refreshController?.abort();
        const controller = new AbortController();
        refreshController = controller;
        try {
            const response = await fetch(url, {
                signal: controller.signal,
                cache: "no-store",
            });
            if (!response.ok) throw new Error("Не удалось обновить список ответов.");
            const html = await response.text();
            if (!controller.signal.aborted) {
                answersList.innerHTML = html;
                answersList.dispatchEvent(new Event("answers-updated", { bubbles: true }));
                notice.hidden = Boolean(document.getElementById(`answer-${answerId}`));
            }
        } catch (error) {
            if (error.name !== "AbortError") notice.hidden = false;
        }
    });
    subscription.subscribe();
    client.connect();
}
