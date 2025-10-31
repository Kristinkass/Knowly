from app import app, db
from models import Topic, Card
from datetime import datetime


def init_database():
    with app.app_context():
        # Создаем базу данных если она не существует
        try:
            db.engine.execute("CREATE DATABASE IF NOT EXISTS knowly_db")
            db.engine.execute("USE knowly_db")
        except:
            pass

        # Создаем таблицы
        db.create_all()

        # Добавляем темы и карточки
        topics_data = [
            {
                'name': 'Программирование',
                'cards': [
                    {
                        'title': 'Первый баг был реальным насекомым',
                        'content': 'В 1947 году операторы компьютера Mark II обнаружили мотылька, застрявшего в реле. Грейс Хоппер вклеила его в журнал с пометкой "First actual case of bug being found". Так родился термин "debugging".'
                    },
                    {
                        'title': 'Язык, который создали за выходные',
                        'content': 'JavaScript был создан Бренданом Айком всего за 10 дней в 1995 году. Изначально он назывался Mocha, затем LiveScript, и только потом JavaScript.'
                    },
                    {
                        'title': 'Программирование без кода',
                        'content': 'Маргарет Гамильтон, директор по программному обеспечению Apollo, придумала термин "software engineering". Её код предотвратил аварию Apollo 11 при посадке на Луну.'
                    }
                ]
            },
            {
                'name': 'История',
                'cards': [
                    {
                        'title': 'Римские дороги существуют до сих пор',
                        'content': 'Некоторые римские дороги используются до сих пор благодаря инновационной конструкции: 4 слоя материалов с дренажными канавами. Дорога Аппия, построенная в 312 г. до н.э., частично сохранилась.'
                    },
                    {
                        'title': 'Эпоха Возрождения и чума',
                        'content': 'Чёрная смерть (1347-1351) уничтожила до 60% населения Европы, но парадоксально ускорила Возрождение: нехватка рабочих привела к технологическим инновациям и росту зарплат.'
                    },
                    {
                        'title': 'Забытая цивилизация Мезоамерики',
                        'content': 'Цивилизация ольмеков (1500-400 до н.э.) создала первую письменность в Америке и гигантские каменные головы. Они изобрели ноль за 1000 лет до индийцев.'
                    }
                ]
            },
            {
                'name': 'Наука',
                'cards': [
                    {
                        'title': 'Коты и квантовая физика',
                        'content': 'Кот Шрёдингера — мысленный эксперимент, показывающий парадокс квантовой суперпозиции. Но реальные квантовые объекты могут находиться в двух состояниях одновременно (как кубиты в квантовых компьютерах).'
                    },
                    {
                        'title': 'Теория относительности в GPS',
                        'content': 'Без учёта теории относительности GPS ошибался бы на 10 км в день! Спутниковые часы идут на 38 микросекунд в день быстрее из-за меньшей гравитации на орбите.'
                    },
                    {
                        'title': 'Квантовое запутывание',
                        'content': 'Частицы могут быть "запутаны" — изменение состояния одной мгновенно влияет на другую, даже если они на противоположных концах галактики. Эйнштейн называл это "spooky action at a distance".'
                    }
                ]
            }
        ]

        for topic_data in topics_data:
            topic = Topic.query.filter_by(name=topic_data['name']).first()
            if not topic:
                topic = Topic(name=topic_data['name'])
                db.session.add(topic)
                db.session.commit()

            for card_data in topic_data['cards']:
                card = Card.query.filter_by(title=card_data['title'], topic_id=topic.id).first()
                if not card:
                    card = Card(
                        topic_id=topic.id,
                        title=card_data['title'],
                        content=card_data['content']
                    )
                    db.session.add(card)

        db.session.commit()
        print("База данных успешно инициализирована с новыми карточками!")


if __name__ == '__main__':
    init_database()