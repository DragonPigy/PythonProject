# Точка входа в приложение
# То, что запускает все нужные процессы

from app import create_app, db

app = create_app()

if __name__ == '__main__':
    with app.app_context():
        db.create_all() #Создание таблиц в бв при запуске
    app.run(debug=True) #Запуск сервера в режиме отладки

