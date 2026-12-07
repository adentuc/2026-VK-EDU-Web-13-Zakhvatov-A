const answers = document.getElementById('answers');

async function connectionToken() {
    const response = await fetch(answers.dataset.tokenUrl, {cache: 'no-store'});
    if (!response.ok) throw new Error('Не удалось подключить обновления ответов.');
    return (await response.json()).token;
}

async function showAnswer(id) {
    if (answers.dataset.page !== '1') {
        alert('Появился новый ответ. Откройте первую страницу ответов или обновите эту страницу.');
        return;
    }
    const url = answers.dataset.answerUrl.replace(/0\/$/, `${id}/`);
    const response = await fetch(url, {cache: 'no-store'});
    if (!response.ok) return;
    const data = await response.json();
    const list = document.getElementById('answer-list');
    const recent = document.getElementById('new-answers');
    list.innerHTML = data.answers;
    for (const card of recent.querySelectorAll('article')) {
        if (document.getElementById('answer-list').querySelector(`#${card.id}`)) card.remove();
    }
    if (!document.getElementById(`answer-${id}`)) recent.insertAdjacentHTML('afterbegin', data.extra);
    document.getElementById('answer-pagination').innerHTML = data.pagination;
    document.getElementById('answer-count').textContent = data.count;
}

const seenAnswers = new Set([...answers.querySelectorAll('article[id^="answer-"]')]
    .map(card => card.id.slice('answer-'.length)));
let updates = Promise.resolve();
const client = new Centrifuge(answers.dataset.endpoint, {getToken: connectionToken});
const subscription = client.newSubscription(answers.dataset.channel);
subscription.on('publication', ({data}) => {
    const id = String(data.answer_id);
    if (!/^\d+$/.test(id) || seenAnswers.has(id)) return;
    seenAnswers.add(id);
    updates = updates.then(() => showAnswer(id)).catch(error => {
        seenAnswers.delete(id);
        console.error('Не удалось показать новый ответ.', error);
    });
});
subscription.subscribe();
client.connect();
