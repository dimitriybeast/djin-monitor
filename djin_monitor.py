import os
import sys
import json
import smtplib
import schedule
import time
from datetime import datetime, timedelta
from email.mime.text import MimeText
from email.mime.multipart import MimeMultipart
import tkinter as tk
from tkinter import ttk, messagebox
import logging
from cryptography.fernet import Fernet

class DJinMonitor:
    def __init__(self):
        self.script_path = os.path.dirname(os.path.abspath(__file__))
        self.config_path = os.path.join(self.script_path, "config")
        self.logs_path = os.path.join(self.script_path, "logs")
        
        os.makedirs(self.config_path, exist_ok=True)
        os.makedirs(self.logs_path, exist_ok=True)
        
        self.setup_logging()
        self.key_file = os.path.join(self.config_path, "key.key")
        self.encryption_key = self.get_encryption_key()
        self.config_file = os.path.join(self.config_path, "config.json")
        self.schedule_file = os.path.join(self.config_path, "schedule.json")
        
        self.settings = None
        self.schedule_data = None
    
    def setup_logging(self):
        log_file = os.path.join(self.logs_path, "DJinMonitor_%s.log" % datetime.now().strftime("%Y-%m-%d"))
        logging.basicConfig(
            level=logging.INFO,
            format='[%(asctime)s] [%(levelname)s] %(message)s',
            handlers=[
                logging.FileHandler(log_file, encoding='utf-8'),
                logging.StreamHandler()
            ]
        )
        self.logger = logging.getLogger()
    
    def get_encryption_key(self):
        if os.path.exists(self.key_file):
            with open(self.key_file, 'rb') as f:
                return f.read()
        else:
            key = Fernet.generate_key()
            with open(self.key_file, 'wb') as f:
                f.write(key)
            return key
    
    def encrypt_password(self, password):
        fernet = Fernet(self.encryption_key)
        return fernet.encrypt(password.encode()).decode()
    
    def decrypt_password(self, encrypted_password):
        fernet = Fernet(self.encryption_key)
        return fernet.decrypt(encrypted_password.encode()).decode()
    
    def load_settings(self):
        if not os.path.exists(self.config_file):
            return None
            
        try:
            with open(self.config_file, 'r', encoding='utf-8') as f:
                config = json.load(f)
            
            if 'encrypted_password' in config:
                config['password'] = self.decrypt_password(config['encrypted_password'])
            
            return config
        except Exception as e:
            self.logger.error("Ошибка загрузки настроек: %s" % str(e))
            return None
    
    def save_settings(self, settings):
        try:
            settings_to_save = settings.copy()
            if 'password' in settings_to_save:
                settings_to_save['encrypted_password'] = self.encrypt_password(settings_to_save['password'])
                del settings_to_save['password']
            
            with open(self.config_file, 'w', encoding='utf-8') as f:
                json.dump(settings_to_save, f, ensure_ascii=False, indent=2)
            
            self.settings = settings
            return True
        except Exception as e:
            self.logger.error("Ошибка сохранения настроек: %s" % str(e))
            return False
    
    def load_schedule(self):
        if not os.path.exists(self.schedule_file):
            return self.create_default_schedule()
            
        try:
            with open(self.schedule_file, 'r', encoding='utf-8') as f:
                return json.load(f)
        except Exception as e:
            self.logger.error("Ошибка загрузки расписания: %s" % str(e))
            return self.create_default_schedule()
    
    def save_schedule(self, schedule_data):
        try:
            with open(self.schedule_file, 'w', encoding='utf-8') as f:
                json.dump(schedule_data, f, ensure_ascii=False, indent=2)
            
            self.schedule_data = schedule_data
            return True
        except Exception as e:
            self.logger.error("Ошибка сохранения расписания: %s" % str(e))
            return False
    
    def create_default_schedule(self):
        default_schedule = {
            "weekdays": [""] * 24,
            "weekend": [""] * 24
        }
        self.save_schedule(default_schedule)
        return default_schedule
    
    def get_current_schedule_element(self):
        now = datetime.now()
        current_hour = now.hour
        is_weekend = now.weekday() >= 5
        
        if is_weekend:
            return self.schedule_data["weekend"][current_hour]
        else:
            return self.schedule_data["weekdays"][current_hour]

class SettingsGUI:
    def __init__(self, monitor):
        self.monitor = monitor
        self.root = tk.Tk()
        self.root.title("DJin Monitor - Настройки")
        self.root.geometry("500x400")
        self.root.resizable(False, False)
        
        self.setup_ui()
    
    def setup_ui(self):
        main_frame = ttk.Frame(self.root, padding="10")
        main_frame.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        
        ttk.Label(main_frame, text="SMTP сервер:").grid(row=0, column=0, sticky=tk.W, pady=5)
        self.smtp_server = ttk.Entry(main_frame, width=40)
        self.smtp_server.grid(row=0, column=1, sticky=(tk.W, tk.E), pady=5)
        self.smtp_server.insert(0, "smtp.gmail.com")
        
        ttk.Label(main_frame, text="Порт:").grid(row=1, column=0, sticky=tk.W, pady=5)
        self.port = ttk.Entry(main_frame, width=40)
        self.port.grid(row=1, column=1, sticky=(tk.W, tk.E), pady=5)
        self.port.insert(0, "587")
        
        ttk.Label(main_frame, text="Email отправителя:").grid(row=2, column=0, sticky=tk.W, pady=5)
        self.from_email = ttk.Entry(main_frame, width=40)
        self.from_email.grid(row=2, column=1, sticky=(tk.W, tk.E), pady=5)
        
        ttk.Label(main_frame, text="Email получателя:").grid(row=3, column=0, sticky=tk.W, pady=5)
        self.to_email = ttk.Entry(main_frame, width=40)
        self.to_email.grid(row=3, column=1, sticky=(tk.W, tk.E), pady=5)
        
        ttk.Label(main_frame, text="Пароль:").grid(row=4, column=0, sticky=tk.W, pady=5)
        self.password = ttk.Entry(main_frame, width=40, show="*")
        self.password.grid(row=4, column=1, sticky=(tk.W, tk.E), pady=5)
        
        ttk.Label(main_frame, text="Путь к логам DJin:").grid(row=5, column=0, sticky=tk.W, pady=5)
        self.log_path = ttk.Entry(main_frame, width=40)
        self.log_path.grid(row=5, column=1, sticky=(tk.W, tk.E), pady=5)
        self.log_path.insert(0, r"C:\Program Files (x86)\Digispot II\Djin\PlaybackLog")
        
        button_frame = ttk.Frame(main_frame)
        button_frame.grid(row=6, column=0, columnspan=2, pady=20)
        
        ttk.Button(button_frame, text="Сохранить", command=self.save_settings).pack(side=tk.LEFT, padx=5)
        ttk.Button(button_frame, text="Настройка расписания", command=self.open_schedule_editor).pack(side=tk.LEFT, padx=5)
        ttk.Button(button_frame, text="Выход", command=self.root.quit).pack(side=tk.LEFT, padx=5)
        
        self.load_existing_settings()
        main_frame.columnconfigure(1, weight=1)
    
    def load_existing_settings(self):
        settings = self.monitor.load_settings()
        if settings:
            self.smtp_server.delete(0, tk.END)
            self.smtp_server.insert(0, settings.get('smtp_server', ''))
            
            self.port.delete(0, tk.END)
            self.port.insert(0, str(settings.get('port', '')))
            
            self.from_email.delete(0, tk.END)
            self.from_email.insert(0, settings.get('from_email', ''))
            
            self.to_email.delete(0, tk.END)
            self.to_email.insert(0, settings.get('to_email', ''))
            
            self.log_path.delete(0, tk.END)
            self.log_path.insert(0, settings.get('djin_log_path', ''))
    
    def save_settings(self):
        try:
            settings = {
                'smtp_server': self.smtp_server.get(),
                'port': int(self.port.get()),
                'from_email': self.from_email.get(),
                'to_email': self.to_email.get(),
                'password': self.password.get(),
                'djin_log_path': self.log_path.get()
            }
            
            if self.monitor.save_settings(settings):
                messagebox.showinfo("Успех", "Настройки успешно сохранены!")
            else:
                messagebox.showerror("Ошибка", "Не удалось сохранить настройки")
                
        except Exception as e:
            messagebox.showerror("Ошибка", "Ошибка при сохранении: %s" % str(e))
    
    def open_schedule_editor(self):
        ScheduleEditor(self.monitor, self.root)
    
    def run(self):
        self.root.mainloop()

class ScheduleEditor:
    def __init__(self, monitor, parent):
        self.monitor = monitor
        self.root = tk.Toplevel(parent)
        self.root.title("Редактор расписания")
        self.root.geometry("600x500")
        
        self.setup_ui()
        self.load_schedule()
    
    def setup_ui(self):
        main_frame = ttk.Frame(self.root, padding="10")
        main_frame.pack(fill=tk.BOTH, expand=True)
        
        notebook = ttk.Notebook(main_frame)
        notebook.pack(fill=tk.BOTH, expand=True, pady=10)
        
        weekdays_frame = ttk.Frame(notebook, padding="5")
        notebook.add(weekdays_frame, text="Будние дни")
        
        ttk.Label(weekdays_frame, text="Расписание на будние дни:", font=('Arial', 10, 'bold')).pack(anchor=tk.W)
        
        weekdays_tree = ttk.Treeview(weekdays_frame, columns=('hour', 'element'), show='headings', height=12)
        weekdays_tree.heading('hour', text='Час')
        weekdays_tree.heading('element', text='Элемент')
        weekdays_tree.column('hour', width=100)
        weekdays_tree.column('element', width=350)
        weekdays_tree.pack(fill=tk.BOTH, expand=True, pady=5)
        
        weekend_frame = ttk.Frame(notebook, padding="5")
        notebook.add(weekend_frame, text="Выходные дни")
        
        ttk.Label(weekend_frame, text="Расписание на выходные дни:", font=('Arial', 10, 'bold')).pack(anchor=tk.W)
        
        weekend_tree = ttk.Treeview(weekend_frame, columns=('hour', 'element'), show='headings', height=12)
        weekend_tree.heading('hour', text='Час')
        weekend_tree.heading('element', text='Элемент')
        weekend_tree.column('hour', width=100)
        weekend_tree.column('element', width=350)
        weekend_tree.pack(fill=tk.BOTH, expand=True, pady=5)
        
        self.weekdays_tree = weekdays_tree
        self.weekend_tree = weekend_tree
        
        edit_frame = ttk.Frame(main_frame)
        edit_frame.pack(fill=tk.X, pady=10)
        
        ttk.Label(edit_frame, text="Час (0-23):").grid(row=0, column=0, padx=5)
        self.hour_var = tk.StringVar()
        ttk.Entry(edit_frame, textvariable=self.hour_var, width=5).grid(row=0, column=1, padx=5)
        
        ttk.Label(edit_frame, text="Элемент:").grid(row=0, column=2, padx=5)
        self.element_var = tk.StringVar()
        ttk.Entry(edit_frame, textvariable=self.element_var, width=40).grid(row=0, column=3, padx=5)
        
        button_frame = ttk.Frame(main_frame)
        button_frame.pack(pady=10)
        
        ttk.Button(button_frame, text="Добавить/Обновить", command=self.add_update_element).pack(side=tk.LEFT, padx=5)
        ttk.Button(button_frame, text="Удалить", command=self.delete_element).pack(side=tk.LEFT, padx=5)
        ttk.Button(button_frame, text="Сохранить расписание", command=self.save_schedule).pack(side=tk.LEFT, padx=5)
        ttk.Button(button_frame, text="Закрыть", command=self.root.destroy).pack(side=tk.LEFT, padx=5)
        
        weekdays_tree.bind('<<TreeviewSelect>>', lambda e: self.on_tree_select(e, 'weekdays'))
        weekend_tree.bind('<<TreeviewSelect>>', lambda e: self.on_tree_select(e, 'weekend'))
    
    def load_schedule(self):
        schedule_data = self.monitor.load_schedule()
        
        for tree in [self.weekdays_tree, self.weekend_tree]:
            for item in tree.get_children():
                tree.delete(item)
        
        for hour, element in enumerate(schedule_data['weekdays']):
            self.weekdays_tree.insert('', 'end', values=(hour, element))
        
        for hour, element in enumerate(schedule_data['weekend']):
            self.weekend_tree.insert('', 'end', values=(hour, element))
    
    def on_tree_select(self, event, day_type):
        tree = event.widget
        selection = tree.selection()
        if selection:
            values = tree.item(selection[0], 'values')
            self.hour_var.set(values[0])
            self.element_var.set(values[1])
    
    def add_update_element(self):
        try:
            hour = int(self.hour_var.get())
            element = self.element_var.get().strip()
            
            if not (0 <= hour <= 23):
                messagebox.showerror("Ошибка", "Час должен быть в диапазоне 0-23")
                return
            
            # Определяем активную вкладку
            current_tab = self.root.nametowidget(self.root.focus_get()).winfo_parent()
            current_tab = self.root.nametowidget(current_tab).winfo_parent()
            current_tab = self.root.nametowidget(current_tab)
            tab_index = current_tab.index(current_tab.select())
            
            if tab_index == 0:
                tree = self.weekdays_tree
            else:
                tree = self.weekend_tree
            
            # Обновляем или добавляем элемент
            items = tree.get_children()
            for item in items:
                if tree.item(item, 'values')[0] == str(hour):
                    tree.item(item, values=(hour, element))
                    break
            else:
                tree.insert('', 'end', values=(hour, element))
            
        except ValueError:
            messagebox.showerror("Ошибка", "Некорректный формат часа")
        except Exception as e:
            messagebox.showerror("Ошибка", "Ошибка при обновлении: %s" % str(e))
    
    def delete_element(self):
        try:
            # Определяем активную вкладку
            current_tab = self.root.nametowidget(self.root.focus_get()).winfo_parent()
            current_tab = self.root.nametowidget(current_tab).winfo_parent()
            current_tab = self.root.nametowidget(current_tab)
            tab_index = current_tab.index(current_tab.select())
            
            if tab_index == 0:
                tree = self.weekdays_tree
            else:
                tree = self.weekend_tree
                
            selection = tree.selection()
            if selection:
                tree.delete(selection[0])
                self.hour_var.set('')
                self.element_var.set('')
        except Exception as e:
            messagebox.showerror("Ошибка", "Ошибка при удалении: %s" % str(e))
    
    def save_schedule(self):
        try:
            schedule_data = {
                'weekdays': [''] * 24,
                'weekend': [''] * 24
            }
            
            for item in self.weekdays_tree.get_children():
                hour, element = self.weekdays_tree.item(item, 'values')
                schedule_data['weekdays'][int(hour)] = element
            
            for item in self.weekend_tree.get_children():
                hour, element = self.weekend_tree.item(item, 'values')
                schedule_data['weekend'][int(hour)] = element
            
            if self.monitor.save_schedule(schedule_data):
                messagebox.showinfo("Успех", "Расписание успешно сохранено!")
            else:
                messagebox.showerror("Ошибка", "Не удалось сохранить расписание")
                
        except Exception as e:
            messagebox.showerror("Ошибка", "Ошибка при сохранении: %s" % str(e))

class EmailNotifier:
    def __init__(self, monitor):
        self.monitor = monitor
    
    def send_email(self, subject, body, is_html=True):
        try:
            settings = self.monitor.settings
            if not settings:
                self.monitor.logger.error("Настройки не загружены для отправки email")
                return False
            
            msg = MimeMultipart()
            msg['From'] = settings['from_email']
            msg['To'] = settings['to_email']
            msg['Subject'] = subject
            
            if is_html:
                msg.attach(MimeText(body, 'html', 'utf-8'))
            else:
                msg.attach(MimeText(body, 'plain', 'utf-8'))
            
            server = smtplib.SMTP(settings['smtp_server'], settings['port'])
            server.starttls()
            server.login(settings['from_email'], settings['password'])
            server.send_message(msg)
            server.quit()
            
            self.monitor.logger.info("Email отправлен: %s" % subject)
            return True
            
        except Exception as e:
            self.monitor.logger.error("Ошибка отправки email: %s" % str(e))
            return False
    
    def get_startup_template(self):
        computer_name = os.environ.get('COMPUTERNAME', 'Unknown')
        user_name = os.environ.get('USERNAME', 'Unknown')
        start_time = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        
        return f"""
        <html>
        <body>
            <h2>DJin Monitor - Мониторинг запущен</h2>
            <p>Система мониторинга успешно запущена на компьютере <b>{computer_name}</b></p>
            <p><b>Пользователь:</b> {user_name}</p>
            <p><b>Время запуска:</b> {start_time}</p>
            <p>Система начала мониторинг выхода рекламы согласно расписанию.</p>
        </body>
        </html>
        """
    
    def get_alert_template(self, element_name):
        computer_name = os.environ.get('COMPUTERNAME', 'Unknown')
        current_time = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        
        return f"""
        <html>
        <body>
            <h2 style="color: red;">ВНИМАНИЕ: проблемы с выходом рекламы</h2>
            <p>На компьютере <b>{computer_name}</b> обнаружены проблемы с выходом рекламы.</p>
            <p><b>Время обнаружения:</b> {current_time}</p>
            <p><b>Не найденный элемент:</b> {element_name}</p>
            <p>Требуется немедленное вмешательство!</p>
        </body>
        </html>
        """

class LogMonitor:
    def __init__(self, monitor):
        self.monitor = monitor
    
    def get_current_log_file(self):
        log_path = self.monitor.settings['djin_log_path']
        today = datetime.now().strftime('%Y-%m-%d')
        log_file = os.path.join(log_path, f"{today}.log")
        
        if os.path.exists(log_file):
            return log_file
        
        # Если файл за сегодня не найден, ищем последний доступный
        try:
            log_files = [f for f in os.listdir(log_path) if f.endswith('.log')]
            if log_files:
                latest_file = max(log_files, key=lambda x: os.path.getctime(os.path.join(log_path, x)))
                return os.path.join(log_path, latest_file)
        except Exception as e:
            self.monitor.logger.error(f"Ошибка поиска лог-файлов: {str(e)}")
        
        return None
    
    def check_log_for_element(self, element, hours_back=1):
        log_file = self.get_current_log_file()
        if not log_file:
            self.monitor.logger.warning("Лог-файл не найден")
            return False
        
        try:
            check_time = datetime.now() - timedelta(hours=hours_back)
            
            with open(log_file, 'r', encoding='utf-8', errors='ignore') as f:
                for line in f:
                    # Ищем элемент в строке
                    if element in line:
                        # Пытаемся извлечь время из строки (формат: YYYY-MM-DD HH:MM:SS)
                        if len(line) >= 19:
                            try:
                                line_time_str = line[:19]
                                line_time = datetime.strptime(line_time_str, '%Y-%m-%d %H:%M:%S')
                                if line_time >= check_time:
                                    self.monitor.logger.info(f"Элемент '{element}' найден в логе")
                                    return True
                            except ValueError:
                                # Если не удалось распарсить время, считаем что элемент актуален
                                self.monitor.logger.info(f"Элемент '{element}' найден в логе (время не распознано)")
                                return True
            return False
            
        except Exception as e:
            self.monitor.logger.error(f"Ошибка чтения лог-файла: {str(e)}")
            return False

def main():
    monitor = DJinMonitor()
    
    # Загрузка настроек
    settings = monitor.load_settings()
    if not settings:
        monitor.logger.info("Настройки не найдены, запуск GUI для настройки")
        gui = SettingsGUI(monitor)
        gui.run()
        
        # Перезагружаем настройки после сохранения
        settings = monitor.load_settings()
        if not settings:
            monitor.logger.error("Настройки не были сохранены, завершение работы")
            return
    
    monitor.settings = settings
    monitor.schedule_data = monitor.load_schedule()
    
    # Инициализация компонентов
    notifier = EmailNotifier(monitor)
    log_monitor = LogMonitor(monitor)
    
    # Отправка уведомления о запуске
    notifier.send_email(
        "DJin Monitor - Мониторинг запущен",
        notifier.get_startup_template()
    )
    
    monitor.logger.info("Мониторинг запущен")
    
    # Переменные для отслеживания состояния
    alert_sent = False
    last_alert_time = None
    
    def check_schedule():
        nonlocal alert_sent, last_alert_time
        
        try:
            current_element = monitor.get_current_schedule_element()
            if current_element and current_element.strip():
                monitor.logger.info(f"Проверка элемента: {current_element}")
                
                element_found = log_monitor.check_log_for_element(current_element)
                
                if element_found:
                    monitor.logger.info(f"Элемент '{current_element}' найден в логах")
                    
                    # Если ранее было отправлено уведомление о проблеме, отправляем уведомление о восстановлении
                    if alert_sent:
                        monitor.logger.info("Восстановление обнаружено после предыдущей проблемы")
                        alert_sent = False
                        last_alert_time = None
                else:
                    monitor.logger.warning(f"Элемент '{current_element}' не найден в логах")
                    
                    # Отправляем уведомление о проблеме, если оно еще не было отправлено или прошло более 4 часов
                    if not alert_sent or (last_alert_time and (datetime.now() - last_alert_time).total_seconds() >= 4 * 3600):
                        notifier.send_email(
                            "ВНИМАНИЕ: реклама не выходит",
                            notifier.get_alert_template(current_element)
                        )
                        alert_sent = True
                        last_alert_time = datetime.now()
                        monitor.logger.info("Уведомление о проблеме отправлено")
            else:
                monitor.logger.info("Нет запланированных элементов для текущего часа")
                
        except Exception as e:
            monitor.logger.error(f"Ошибка при проверке расписания: {str(e)}")
    
    # Настройка периодической проверки
    schedule.every(5).minutes.do(check_schedule)
    
    monitor.logger.info("Запуск основного цикла мониторинга")
    
    # Основной цикл
    while True:
        try:
            schedule.run_pending()
            time.sleep(60)
        except KeyboardInterrupt:
            monitor.logger.info("Мониторинг остановлен пользователем")
            break
        except Exception as e:
            monitor.logger.error(f"Ошибка в основном цикле: {str(e)}")
            time.sleep(300)

if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "--setup":
        monitor = DJinMonitor()
        gui = SettingsGUI(monitor)
        gui.run()
    else:
        main()
