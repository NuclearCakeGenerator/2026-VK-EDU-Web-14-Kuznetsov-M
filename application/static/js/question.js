const acceptButtons = document.querySelectorAll("[data-accept-answer]");

for (const button of acceptButtons) {
    button.addEventListener("click", () => {
        const shouldAccept = button.getAttribute("aria-pressed") === "false";

        for (const option of acceptButtons) {
            const isAccepted = option === button && shouldAccept;
            option.setAttribute("aria-pressed", isAccepted);
            option.classList.toggle("active", isAccepted);
        }
    });
}

const answerForm = document.querySelector("#answer-form");
const answerStatus = document.querySelector("#answer-status");

answerForm.addEventListener("submit", (event) => {
    event.preventDefault();
    answerStatus.textContent = "Публикация ответов будет доступна после подключения сервера.";
});
