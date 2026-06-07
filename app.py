import tkinter as tk
from tkinter import filedialog, messagebox, ttk

from admission_model import (
    CLASSES,
    FORMS,
    SPECIALTY_PARAMS,
    SPECIALTIES,
    AdmissionNeuralNetwork,
    create_model,
    generate_demo_dataset,
    index_to_result,
    load_csv,
    save_csv,
    validate_record,
)


class AdmissionApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Прогнозирование поступления абитуриента")
        self.geometry("1040x720")
        self.minsize(960, 650)

        self.records = generate_demo_dataset()
        self.model = None
        self.last_history = []

        self._build_styles()
        self._build_ui()
        self._refresh_table()
        self._log("Загружен демонстрационный набор данных: 360 записей.")

    def _build_styles(self):
        style = ttk.Style(self)
        if "clam" in style.theme_names():
            style.theme_use("clam")
        style.configure("TButton", padding=6)
        style.configure("Title.TLabel", font=("Segoe UI", 15, "bold"))
        style.configure("Section.TLabelframe.Label", font=("Segoe UI", 10, "bold"))

    def _build_ui(self):
        header = ttk.Frame(self, padding=(14, 12, 14, 4))
        header.pack(fill=tk.X)
        ttk.Label(
            header,
            text="Нейросетевая экспертная система для приемной комиссии ГАПОУ СО Новоузенский агротехнологический техникум",
            style="Title.TLabel",
        ).pack(anchor=tk.W)

        self.notebook = ttk.Notebook(self)
        self.notebook.pack(fill=tk.BOTH, expand=True, padx=12, pady=10)

        self.train_tab = ttk.Frame(self.notebook, padding=12)
        self.predict_tab = ttk.Frame(self.notebook, padding=12)
        self.data_tab = ttk.Frame(self.notebook, padding=12)

        self.notebook.add(self.train_tab, text="Обучение")
        self.notebook.add(self.predict_tab, text="Прогноз")
        self.notebook.add(self.data_tab, text="Данные")

        self._build_train_tab()
        self._build_predict_tab()
        self._build_data_tab()

    def _build_train_tab(self):
        controls = ttk.LabelFrame(self.train_tab, text="Параметры обучения", padding=12, style="Section.TLabelframe")
        controls.pack(fill=tk.X)

        self.epochs_var = tk.IntVar(value=700)
        self.hidden_var = tk.IntVar(value=16)
        self.lr_var = tk.DoubleVar(value=0.08)

        ttk.Label(controls, text="Эпохи").grid(row=0, column=0, sticky=tk.W, padx=(0, 8), pady=4)
        ttk.Spinbox(controls, from_=100, to=3000, increment=50, textvariable=self.epochs_var, width=10).grid(
            row=0, column=1, sticky=tk.W, pady=4
        )
        ttk.Label(controls, text="Нейроны скрытого слоя").grid(row=0, column=2, sticky=tk.W, padx=(24, 8), pady=4)
        ttk.Spinbox(controls, from_=4, to=64, increment=2, textvariable=self.hidden_var, width=10).grid(
            row=0, column=3, sticky=tk.W, pady=4
        )
        ttk.Label(controls, text="Скорость обучения").grid(row=0, column=4, sticky=tk.W, padx=(24, 8), pady=4)
        ttk.Spinbox(controls, from_=0.01, to=0.5, increment=0.01, textvariable=self.lr_var, width=10).grid(
            row=0, column=5, sticky=tk.W, pady=4
        )

        button_row = ttk.Frame(self.train_tab)
        button_row.pack(fill=tk.X, pady=(12, 8))
        ttk.Button(button_row, text="Обучить нейросеть", command=self.train_model).pack(side=tk.LEFT)
        ttk.Button(button_row, text="Сохранить модель", command=self.save_model).pack(side=tk.LEFT, padx=8)
        ttk.Button(button_row, text="Загрузить модель", command=self.load_model).pack(side=tk.LEFT)

        log_frame = ttk.LabelFrame(self.train_tab, text="Журнал обучения", padding=8, style="Section.TLabelframe")
        log_frame.pack(fill=tk.BOTH, expand=True, pady=(8, 0))
        self.log_text = tk.Text(log_frame, height=18, wrap=tk.WORD, font=("Consolas", 10))
        self.log_text.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar = ttk.Scrollbar(log_frame, orient=tk.VERTICAL, command=self.log_text.yview)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        self.log_text.configure(yscrollcommand=scrollbar.set)

    def _build_predict_tab(self):
        form = ttk.LabelFrame(self.predict_tab, text="Данные абитуриента после 9 класса", padding=12, style="Section.TLabelframe")
        form.pack(side=tk.LEFT, fill=tk.Y)

        self.input_vars = {
            "avg_certificate": tk.DoubleVar(value=4.10),
            "math_grade": tk.IntVar(value=4),
            "russian_grade": tk.IntVar(value=4),
            "profile_grade": tk.IntVar(value=4),
            "specialty": tk.StringVar(value=SPECIALTIES[0]),
            "education_form": tk.StringVar(value=FORMS[0]),
            "places": tk.IntVar(value=SPECIALTY_PARAMS[SPECIALTIES[0]]["places"]),
            "competition": tk.DoubleVar(value=SPECIALTY_PARAMS[SPECIALTIES[0]]["competition"]),
            "previous_pass_score": tk.DoubleVar(value=SPECIALTY_PARAMS[SPECIALTIES[0]]["pass_score"]),
            "benefit": tk.IntVar(value=0),
            "olympiad": tk.IntVar(value=0),
        }

        fields = [
            ("Средний балл аттестата", "avg_certificate", 3.0, 5.0, 0.01),
            ("Оценка по математике", "math_grade", 2, 5, 1),
            ("Оценка по русскому языку", "russian_grade", 2, 5, 1),
            ("Оценка по профильному предмету", "profile_grade", 2, 5, 1),
            ("Количество мест", "places", 10, 120, 1),
            ("Конкурс, чел./место", "competition", 1.0, 8.0, 0.1),
            ("Проходной балл прошлого года", "previous_pass_score", 3.0, 5.0, 0.01),
        ]

        row = 0
        for label, key, low, high, step in fields:
            ttk.Label(form, text=label).grid(row=row, column=0, sticky=tk.W, pady=5, padx=(0, 12))
            ttk.Spinbox(
                form,
                from_=low,
                to=high,
                increment=step,
                textvariable=self.input_vars[key],
                width=16,
            ).grid(row=row, column=1, sticky=tk.W, pady=5)
            row += 1

        ttk.Label(form, text="Специальность").grid(row=row, column=0, sticky=tk.W, pady=5, padx=(0, 12))
        self.specialty_combobox = ttk.Combobox(
            form,
            textvariable=self.input_vars["specialty"],
            values=SPECIALTIES,
            state="readonly",
            width=28,
        )
        self.specialty_combobox.grid(row=row, column=1, sticky=tk.W, pady=5)
        self.specialty_combobox.bind("<<ComboboxSelected>>", self._on_specialty_changed)
        row += 1

        ttk.Label(form, text="Форма обучения").grid(row=row, column=0, sticky=tk.W, pady=5, padx=(0, 12))
        self.form_combobox = ttk.Combobox(
            form,
            textvariable=self.input_vars["education_form"],
            values=SPECIALTY_PARAMS[SPECIALTIES[0]]["forms"],
            state="readonly",
            width=28,
        )
        self.form_combobox.grid(row=row, column=1, sticky=tk.W, pady=5)
        row += 1

        ttk.Checkbutton(form, text="Есть льгота", variable=self.input_vars["benefit"]).grid(
            row=row, column=0, sticky=tk.W, pady=(10, 4)
        )
        ttk.Checkbutton(form, text="Есть олимпиадное достижение", variable=self.input_vars["olympiad"]).grid(
            row=row, column=1, sticky=tk.W, pady=(10, 4)
        )
        row += 1

        ttk.Button(form, text="Получить прогноз", command=self.predict).grid(row=row, column=0, columnspan=2, sticky=tk.EW, pady=(16, 0))

        result_frame = ttk.LabelFrame(self.predict_tab, text="Результат", padding=16, style="Section.TLabelframe")
        result_frame.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(14, 0))

        self.result_label = ttk.Label(result_frame, text="Сначала обучите или загрузите модель.", font=("Segoe UI", 14, "bold"))
        self.result_label.pack(anchor=tk.W)
        self.probability_label = ttk.Label(result_frame, text="", font=("Segoe UI", 11))
        self.probability_label.pack(anchor=tk.W, pady=(12, 8))

        self.recommendation_text = tk.Text(result_frame, height=12, wrap=tk.WORD, font=("Segoe UI", 10))
        self.recommendation_text.pack(fill=tk.BOTH, expand=True, pady=(8, 0))
        self.recommendation_text.insert(tk.END, "Здесь появится пояснение прогноза.")
        self.recommendation_text.configure(state=tk.DISABLED)

    def _on_specialty_changed(self, event=None):
        specialty = self.input_vars["specialty"].get()
        params = SPECIALTY_PARAMS[specialty]
        forms = params["forms"]
        self.form_combobox.configure(values=forms)
        if self.input_vars["education_form"].get() not in forms:
            self.input_vars["education_form"].set(forms[0])
        self.input_vars["places"].set(params["places"])
        self.input_vars["competition"].set(params["competition"])
        self.input_vars["previous_pass_score"].set(params["pass_score"])

    def _build_data_tab(self):
        buttons = ttk.Frame(self.data_tab)
        buttons.pack(fill=tk.X, pady=(0, 8))
        ttk.Button(buttons, text="Загрузить CSV", command=self.load_dataset).pack(side=tk.LEFT)
        ttk.Button(buttons, text="Сохранить демо CSV", command=self.save_demo_dataset).pack(side=tk.LEFT, padx=8)
        ttk.Button(buttons, text="Сгенерировать демо-данные", command=self.generate_demo).pack(side=tk.LEFT)

        columns = ("avg", "math", "rus", "profile", "specialty", "form", "places", "competition", "pass", "benefit", "olympiad", "result")
        self.table = ttk.Treeview(self.data_tab, columns=columns, show="headings", height=20)
        headings = {
            "avg": "Ср. балл",
            "math": "Матем.",
            "rus": "Русский",
            "profile": "Проф.",
            "specialty": "Специальность",
            "form": "Форма",
            "places": "Места",
            "competition": "Конкурс",
            "pass": "Прох. балл",
            "benefit": "Льгота",
            "olympiad": "Олимп.",
            "result": "Итог",
        }
        widths = {
            "avg": 70,
            "math": 65,
            "rus": 70,
            "profile": 60,
            "specialty": 180,
            "form": 75,
            "places": 65,
            "competition": 75,
            "pass": 80,
            "benefit": 60,
            "olympiad": 60,
            "result": 205,
        }
        for column in columns:
            self.table.heading(column, text=headings[column])
            self.table.column(column, width=widths[column], anchor=tk.W)
        self.table.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar = ttk.Scrollbar(self.data_tab, orient=tk.VERTICAL, command=self.table.yview)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        self.table.configure(yscrollcommand=scrollbar.set)

    def _log(self, text):
        self.log_text.insert(tk.END, text + "\n")
        self.log_text.see(tk.END)
        self.update_idletasks()

    def _refresh_table(self):
        for item in self.table.get_children():
            self.table.delete(item)
        for record in self.records[:250]:
            self.table.insert(
                "",
                tk.END,
                values=(
                    record["avg_certificate"],
                    record["math_grade"],
                    record["russian_grade"],
                    record["profile_grade"],
                    record["specialty"],
                    record["education_form"],
                    record["places"],
                    record["competition"],
                    record["previous_pass_score"],
                    "да" if record["benefit"] else "нет",
                    "да" if record["olympiad"] else "нет",
                    index_to_result(record["result"]),
                ),
            )

    def train_model(self):
        if len(self.records) < 20:
            messagebox.showwarning("Недостаточно данных", "Для обучения нужно хотя бы 20 записей.")
            return
        try:
            self.model = create_model(hidden_size=self.hidden_var.get())
            self._log("")
            self._log(f"Начато обучение: записей {len(self.records)}, эпох {self.epochs_var.get()}.")
            history, test_records = self.model.train(
                self.records,
                epochs=self.epochs_var.get(),
                learning_rate=self.lr_var.get(),
            )
            self.last_history = history
            for row in history:
                self._log(
                    "Эпоха {epoch:4d}: ошибка={loss:.4f}, точность обучения={train_accuracy:.1%}, "
                    "точность проверки={test_accuracy:.1%}".format(**row)
                )
            self._log(f"Обучение завершено. Проверочная выборка: {len(test_records)} записей.")
            messagebox.showinfo("Готово", "Нейросеть обучена.")
        except Exception as error:
            messagebox.showerror("Ошибка обучения", str(error))

    def predict(self):
        if self.model is None:
            self.model = create_model(hidden_size=self.hidden_var.get())
            self.model.train(self.records, epochs=500, learning_rate=0.08)
            self._log("Модель была автоматически обучена на текущем наборе данных.")

        try:
            record = {key: var.get() for key, var in self.input_vars.items()}
            record["avg_certificate"] = float(record["avg_certificate"])
            record["math_grade"] = int(record["math_grade"])
            record["russian_grade"] = int(record["russian_grade"])
            record["profile_grade"] = int(record["profile_grade"])
            record["places"] = int(record["places"])
            record["competition"] = float(record["competition"])
            record["previous_pass_score"] = float(record["previous_pass_score"])
            record["benefit"] = int(record["benefit"])
            record["olympiad"] = int(record["olympiad"])
            validate_record(record)
            predicted, probabilities = self.model.predict(record)
            self.result_label.configure(text=index_to_result(predicted).capitalize())
            self.probability_label.configure(
                text=(
                    f"Низкая: {probabilities[0]:.1%}   "
                    f"Средняя: {probabilities[1]:.1%}   "
                    f"Высокая: {probabilities[2]:.1%}"
                )
            )
            self._show_recommendation(record, predicted, probabilities)
        except Exception as error:
            messagebox.showerror("Ошибка прогноза", str(error))

    def _show_recommendation(self, record, predicted, probabilities):
        strongest = max(probabilities)
        lines = [
            f"Выбранное направление: {record['specialty']}.",
            f"Форма обучения: {record['education_form']}.",
            f"Уверенность модели по выбранному классу: {strongest:.1%}.",
            "",
        ]
        if predicted == 2:
            lines.append("Рекомендация: шансы хорошие, можно подавать заявление на выбранную специальность.")
        elif predicted == 1:
            lines.append("Рекомендация: шансы средние. Желательно рассмотреть дополнительную специальность с меньшим конкурсом.")
        else:
            lines.append("Рекомендация: риск непоступления высокий. Стоит выбрать платную форму или направление с меньшим проходным баллом.")

        if record["avg_certificate"] < record["previous_pass_score"]:
            lines.append("Средний балл ниже проходного балла прошлого года, это снижает прогноз.")
        if record["competition"] > 5:
            lines.append("Высокий конкурс на место заметно повышает риск.")
        if record["benefit"] or record["olympiad"]:
            lines.append("Льготы или достижения улучшают прогноз модели.")

        self.recommendation_text.configure(state=tk.NORMAL)
        self.recommendation_text.delete("1.0", tk.END)
        self.recommendation_text.insert(tk.END, "\n".join(lines))
        self.recommendation_text.configure(state=tk.DISABLED)

    def load_dataset(self):
        path = filedialog.askopenfilename(
            title="Выберите CSV с данными абитуриентов",
            filetypes=[("CSV files", "*.csv"), ("All files", "*.*")],
        )
        if not path:
            return
        try:
            self.records = load_csv(path)
            self.model = None
            self._refresh_table()
            self._log(f"Загружен CSV: {path}. Записей: {len(self.records)}.")
        except Exception as error:
            messagebox.showerror("Ошибка загрузки", str(error))

    def save_demo_dataset(self):
        path = filedialog.asksaveasfilename(
            title="Сохранить демонстрационный CSV",
            defaultextension=".csv",
            filetypes=[("CSV files", "*.csv")],
            initialfile="applicants_demo.csv",
        )
        if not path:
            return
        try:
            save_csv(path, self.records)
            self._log(f"CSV сохранен: {path}.")
        except Exception as error:
            messagebox.showerror("Ошибка сохранения", str(error))

    def generate_demo(self):
        self.records = generate_demo_dataset()
        self.model = None
        self._refresh_table()
        self._log("Сгенерирован новый демонстрационный набор данных.")

    def save_model(self):
        if self.model is None:
            messagebox.showwarning("Нет модели", "Сначала обучите нейросеть.")
            return
        path = filedialog.asksaveasfilename(
            title="Сохранить модель",
            defaultextension=".json",
            filetypes=[("JSON files", "*.json")],
            initialfile="admission_model.json",
        )
        if not path:
            return
        try:
            self.model.save(path)
            self._log(f"Модель сохранена: {path}.")
        except Exception as error:
            messagebox.showerror("Ошибка сохранения", str(error))

    def load_model(self):
        path = filedialog.askopenfilename(
            title="Загрузить модель",
            filetypes=[("JSON files", "*.json"), ("All files", "*.*")],
        )
        if not path:
            return
        try:
            self.model = AdmissionNeuralNetwork.load(path)
            self._log(f"Модель загружена: {path}.")
        except Exception as error:
            messagebox.showerror("Ошибка загрузки", str(error))


if __name__ == "__main__":
    AdmissionApp().mainloop()
