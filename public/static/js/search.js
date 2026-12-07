const searchInput = document.querySelector('[data-suggestions-url]');
const suggestions = document.getElementById('search-suggestions');
let debounceTimer;
let searchRequest;

searchInput.addEventListener('input', () => {
    clearTimeout(debounceTimer);
    searchRequest?.abort();
    suggestions.replaceChildren();
    suggestions.hidden = true;
    const term = searchInput.value.trim();
    if (term.length < 2) return;

    debounceTimer = setTimeout(async () => {
        searchRequest = new AbortController();
        const url = new URL(searchInput.dataset.suggestionsUrl, location.href);
        url.searchParams.set('q', term);
        try {
            const response = await fetch(url, {signal: searchRequest.signal});
            if (!response.ok) return;
            const data = await response.json();
            if (searchInput.value.trim() !== term) return;
            for (const item of data.results) {
                const link = document.createElement('a');
                link.className = 'list-group-item list-group-item-action';
                link.href = item.url;
                link.textContent = item.title;
                suggestions.append(link);
            }
            suggestions.hidden = !suggestions.childElementCount;
        } catch (error) {
            if (error.name !== 'AbortError') console.error('Не удалось загрузить подсказки.', error);
        }
    }, 300);
});

function closeSuggestions() {
    clearTimeout(debounceTimer);
    searchRequest?.abort();
    suggestions.hidden = true;
}

searchInput.form.addEventListener('keydown', event => {
    if (event.key === 'Escape') {
        closeSuggestions();
        searchInput.focus();
    }
    if (event.key === 'ArrowDown' && !suggestions.hidden && event.target === searchInput) {
        event.preventDefault();
        suggestions.firstElementChild?.focus();
    }
});
searchInput.form.addEventListener('focusout', event => {
    if (!searchInput.form.contains(event.relatedTarget)) closeSuggestions();
});
