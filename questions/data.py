from datetime import datetime, timedelta

OLDER_QUESTION_DATE = datetime.fromisoformat("2026-12-07T12:00:00+03:00")
EXAMPLE_ANSWER_DATE = datetime.fromisoformat("2026-12-10T11:20:00+03:00")

QUESTIONS = [
    {
        "id": 35,
        "title": "Как сделать две колонки в Bootstrap?",
        "text": "Хочу, чтобы на широком экране боковая колонка была справа, а на телефоне переходила под основной блок.",
        "author": "Анна",
        "created_at": datetime.fromisoformat("2026-12-10T10:15:00+03:00"),
        "tags": ("Bootstrap", "CSS"),
        "score": 7,
        "vote": 0,
        "answers": [
            {
                "author": "Иван",
                "text": "Помести обе колонки в .row. Задай основной колонке col-12 col-md-8, а боковой - col-12 col-md-4.",
                "created_at": datetime.fromisoformat("2026-12-10T10:42:00+03:00"),
                "score": 5,
                "vote": 1,
                "accepted": True,
            },
            {
                "author": "Мария",
                "text": "Поставь основной блок первым, а боковой - вторым в HTML. Тогда на телефоне боковой блок окажется снизу.",
                "created_at": datetime.fromisoformat("2026-12-10T11:05:00+03:00"),
                "score": 2,
                "vote": 0,
                "accepted": False,
            },
            {
                "author": "Олег",
                "text": "Для отступов между колонками можно добавить класс g-3 на строку.",
                "created_at": datetime.fromisoformat("2026-12-10T11:20:00+03:00"),
                "score": 1,
                "vote": 0,
                "accepted": False,
            },
        ] + [
            {
                "author": "Участник",
                "text": f"Пример ответа {number} для проверки постраничного отображения.",
                "created_at": EXAMPLE_ANSWER_DATE + timedelta(minutes=number),
                "score": 0,
                "vote": 0,
                "accepted": False,
            }
            for number in range(1, 29)
        ],
    },
    {
        "id": 36,
        "title": "Чем отличается section от article?",
        "text": "Разбираюсь в семантических тегах HTML и хочу понять, какой тег использовать для карточки вопроса.",
        "author": "Иван",
        "created_at": datetime.fromisoformat("2026-12-09T18:40:00+03:00"),
        "tags": ("HTML",),
        "score": 12,
        "vote": 1,
        "answers": [
            {
                "author": "Анна",
                "text": "Карточка вопроса подходит для article, потому что её можно прочитать как самостоятельный материал.",
                "created_at": datetime.fromisoformat("2026-12-09T19:00:00+03:00"),
                "score": 4,
                "vote": 0,
                "accepted": True,
            },
            {
                "author": "Олег",
                "text": "А section подойдёт для всего блока ответов с общим заголовком.",
                "created_at": datetime.fromisoformat("2026-12-09T19:20:00+03:00"),
                "score": 2,
                "vote": 0,
                "accepted": False,
            },
        ],
    },
    {
        "id": 37,
        "title": "Как обработать нажатие кнопки в JavaScript?",
        "text": "Пробую изменить число на странице по нажатию кнопки. Как подключить обработчик события click?",
        "author": "Мария",
        "created_at": datetime.fromisoformat("2026-12-08T14:05:00+03:00"),
        "tags": ("JavaScript", "HTML"),
        "score": -2,
        "vote": -1,
        "answers": [
            {
                "author": "Иван",
                "text": "Найди кнопку через document.querySelector и передай функцию в button.addEventListener('click', ...).",
                "created_at": datetime.fromisoformat("2026-12-08T14:25:00+03:00"),
                "score": 3,
                "vote": 0,
                "accepted": False,
            },
        ],
    },
] + [
    {
        "id": 37 + number,
        "title": f"Пример вопроса по HTML №{number}",
        "text": "Тестовый вопрос для проверки списка и переходов между страницами.",
        "author": "Участник",
        "created_at": OLDER_QUESTION_DATE - timedelta(minutes=number),
        "tags": ("HTML",),
        "score": 0,
        "vote": 0,
        "answers": [],
    }
    for number in range(1, 21)
]
