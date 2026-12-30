async function sendAction(form, data) {
    const response = await fetch(form.action, {
        method: "POST",
        headers: {
            Accept: "application/json",
            "X-CSRFToken": data.get("csrfmiddlewaretoken"),
        },
        body: data,
        credentials: "same-origin",
    });
    if (response.status === 401) {
        window.location.assign(form.dataset.loginUrl);
        return null;
    }
    const result = await response.json().catch(() => null);
    if (!response.ok || !result) {
        throw new Error(result?.error || "Не удалось выполнить действие. Обновите страницу и попробуйте ещё раз.");
    }
    return result;
}

function reportError(form, error) {
    form.querySelector("[data-ajax-error]").textContent = error.message || "Ошибка запроса.";
}

function bindVoteForms(root) {
    for (const form of root.querySelectorAll("[data-vote-form]")) {
        const buttons = [...form.querySelectorAll("button[data-vote]")];
        form.addEventListener("submit", async (event) => {
            event.preventDefault();
            const button = event.submitter;
            if (!button || button.disabled) return;

            const data = new FormData(form);
            data.set("value", button.value === form.dataset.vote ? "0" : button.value);
            form.querySelector("[data-ajax-error]").textContent = "";
            for (const option of buttons) option.disabled = true;
            try {
                const result = await sendAction(form, data);
                if (!result) return;
                form.dataset.vote = result.vote;
                form.querySelector("[data-score]").textContent = result.score;
                for (const option of buttons) {
                    option.setAttribute("aria-pressed", option.value === String(result.vote));
                }
            } catch (error) {
                reportError(form, error);
            } finally {
                for (const option of buttons) option.disabled = false;
            }
        });
    }
}

function bindAcceptForms(root) {
    for (const form of root.querySelectorAll("[data-accept-form]")) {
        form.addEventListener("submit", async (event) => {
            event.preventDefault();
            const button = event.submitter;
            if (!button || button.disabled) return;

            const data = new FormData(form);
            data.set("answer_id", button.getAttribute("aria-pressed") === "true" ? "0" : button.value);
            form.querySelector("[data-ajax-error]").textContent = "";
            const acceptForms = document.querySelectorAll("[data-accept-form]");
            for (const option of acceptForms) option.querySelector("button").disabled = true;
            try {
                const result = await sendAction(form, data);
                if (!result) return;
                const answerId = String(result.answer_id);
                for (const option of acceptForms) {
                    const control = option.querySelector("button");
                    const isCorrect = option.dataset.answer === answerId;
                    control.setAttribute("aria-pressed", isCorrect);
                    control.textContent = isCorrect ? "Снять отметку" : "Отметить правильным";
                }
                for (const badge of document.querySelectorAll("[data-correct-badge]")) {
                    badge.hidden = badge.dataset.correctBadge !== answerId;
                }
            } catch (error) {
                reportError(form, error);
            } finally {
                for (const option of acceptForms) option.querySelector("button").disabled = false;
            }
        });
    }
}

bindVoteForms(document);
bindAcceptForms(document);
document.addEventListener("answers-updated", (event) => {
    bindVoteForms(event.target);
    bindAcceptForms(event.target);
});
