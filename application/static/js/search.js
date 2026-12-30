const search = document.querySelector("#search");
const suggestions = document.querySelector("#search-suggestions");
const searchForm = search.form;
let searchTimer;
let searchController;

function clearSuggestions() {
    clearTimeout(searchTimer);
    searchController?.abort();
    suggestions.replaceChildren();
    suggestions.hidden = true;
}

search.addEventListener("input", () => {
    clearSuggestions();
    const query = search.value.trim();
    if (query.length < 2) return;

    searchTimer = setTimeout(async () => {
        const controller = new AbortController();
        searchController = controller;
        const url = new URL(searchForm.dataset.suggestionsUrl, window.location.href);
        url.searchParams.set("q", query);
        try {
            const response = await fetch(url, { signal: controller.signal });
            if (!response.ok) return;
            const { results } = await response.json();
            if (controller.signal.aborted) return;

            for (const result of results) {
                const item = document.createElement("li");
                item.className = "list-group-item";
                const link = document.createElement("a");
                link.href = result.url;
                link.textContent = result.title;
                item.append(link);
                suggestions.append(item);
            }
            suggestions.hidden = results.length === 0;
        } catch (error) {
            if (error.name !== "AbortError") clearSuggestions();
        }
    }, 300);
});

searchForm.parentElement.addEventListener("keydown", (event) => {
    if (event.key === "Escape") {
        search.focus();
        clearSuggestions();
    }
});
searchForm.parentElement.addEventListener("focusout", (event) => {
    if (!searchForm.parentElement.contains(event.relatedTarget)) clearSuggestions();
});
