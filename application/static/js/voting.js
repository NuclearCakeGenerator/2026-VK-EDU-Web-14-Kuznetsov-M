for (const widget of document.querySelectorAll("[data-voting]")) {
    const buttons = widget.querySelectorAll("[data-vote]");
    const score = widget.querySelector("[data-score]");
    const pressedButton = widget.querySelector('[aria-pressed="true"]');

    let vote = Number(pressedButton?.dataset.vote ?? 0);
    const scoreWithoutVote = Number(score.textContent) - vote;

    for (const button of buttons) {
        button.addEventListener("click", () => {
            const clickedVote = Number(button.dataset.vote);
            vote = vote === clickedVote ? 0 : clickedVote;

            for (const option of buttons) {
                option.setAttribute("aria-pressed", Number(option.dataset.vote) === vote);
            }

            score.textContent = scoreWithoutVote + vote;
        });
    }
}
