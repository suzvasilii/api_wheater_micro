import pyttsx3
import sys
from PyQt5.QtWidgets import QApplication, QMainWindow
from PyQt5.QtCore import pyqtSignal, pyqtSlot, QThread, QObject, QTimer
from app import Ui_MainWindow
import requests
import speech_recognition as sr

API_KEY='f5e0ba04934b9dc2737c62bd907014ba'

# Операции поиска данных будут выполняться в отдельном потоке
class SearchWorker(QObject):
    done = pyqtSignal(str)

    def __init__(self,city):
        super().__init__()
        self.city = city

    pyqtSlot()
    def run(self):
        try:
            print("пошел запрос с городом", self.city)
            res = requests.get(f"http://api.openweathermap.org/data/2.5/weather?q={self.city}&lang=ru&units=metric&appid={API_KEY}")
            data = res.json()
            text = f"Регион: {data['name']}. Температура: {data['main']['temp']} градусов по Цельсию. {data['weather'][0]['description']}"
        except Exception as e:
            text = "Я вас не понимаю!"
        finally:
            self.done.emit(text)

class ApplicationMainWindow(QMainWindow):
    def __init__(self):
        super(ApplicationMainWindow, self).__init__()
        self.ui = Ui_MainWindow()
        self.ui.setupUi(self)
        self.r = sr.Recognizer()
        self.ui.get_wheather_btn.clicked.connect(self.__start_search)

    def __start_search(self):
        # Меняем UI при нажатии на кнопку и ждем 1 секунду, чтобы он успел обновиться
        self.ui.get_wheather_btn.setEnabled(False)
        self.ui.get_wheather_btn.setText("Говорите...")
        self.timer = QTimer()
        self.timer.singleShot(1000, self.__start_speech)

    def __start_speech(self):
        # Пробуем стичать данные из микрофона пользователя
        try:
            with sr.Microphone(device_index=1) as source:
                audio = self.r.listen(source)
            self.city = self.r.recognize_google(audio,language='ru-RU')
            # Запускаем отдельный поток для поиска данных по погоде в городе self.city
            self.__init_search_worker()
        except Exception as e:
            print("При попытке доступа к микрофону произошла ошибка:", e)
 
    def __init_search_worker(self):
        # Создаем экземпляры worker и thread и перемещаем worker в thread
        self.search_worker = SearchWorker(self.city)
        self.search_thread = QThread()
        self.search_worker.moveToThread(self.search_thread)
        # Подключаем сигналы и запускаем поток
        self.search_worker.done.connect(self.__on_worker_done)
        self.search_thread.started.connect(self.search_worker.run)
        self.search_thread.start()
    
    def __on_worker_done(self, text):
        # По завершению search_worker выходим из потока
        self.ui.get_wheather_btn.setText("Идет прогноз...")
        self.search_thread.quit()
        # Ждем какое-то время, чтобы поток успел корректно завершиться
        self.search_thread.wait(1000)
        # Удаляем worker и поток для очистки памяти
        self.search_worker.deleteLater()
        self.search_thread.deleteLater()
        # Воспроизводим данные, которые получили
        self.replay(text)

    def replay(self,text):
        engine = pyttsx3.init()
        engine.say(text)
        engine.runAndWait()
        engine.stop()
        self.ui.get_wheather_btn.setEnabled(True)
        self.ui.get_wheather_btn.setText("Получить прогноз")

def main():
    try:
        app = QApplication(sys.argv)
        mainW = ApplicationMainWindow()
        mainW.show()
        app.exec_()
    except Exception as e:
        print("Ошибка при запуске приложения: ", e)

main()