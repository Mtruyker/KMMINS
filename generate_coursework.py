from collections import Counter
from pathlib import Path
import time

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_CELL_VERTICAL_ALIGNMENT
from docx.shared import Cm, Inches, Pt
from PIL import ImageGrab

from admission_model import CLASSES, SPECIALTIES, create_model, index_to_result, load_csv


PROJECT_DIR = Path(__file__).resolve().parent
SCREEN_DIR = PROJECT_DIR / "screenshots"
REPORT_PATH = PROJECT_DIR / "Kursovaya_prognozirovanie_postupleniya_NAT.docx"


def set_run_font(run, size=14, bold=False):
    run.font.name = "Times New Roman"
    run.font.size = Pt(size)
    run.bold = bold


def add_paragraph(doc, text="", align=None, size=14, bold=False, first_line=True):
    paragraph = doc.add_paragraph()
    if align is not None:
        paragraph.alignment = align
    paragraph_format = paragraph.paragraph_format
    paragraph_format.line_spacing = 1.5
    paragraph_format.space_after = Pt(0)
    if first_line:
        paragraph_format.first_line_indent = Cm(1.25)
    run = paragraph.add_run(text)
    set_run_font(run, size=size, bold=bold)
    return paragraph


def add_heading(doc, text):
    paragraph = doc.add_paragraph()
    paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
    paragraph.paragraph_format.space_before = Pt(12)
    paragraph.paragraph_format.space_after = Pt(6)
    run = paragraph.add_run(text)
    set_run_font(run, size=14, bold=True)
    return paragraph


def add_bullets(doc, items):
    for item in items:
        paragraph = doc.add_paragraph(style=None)
        paragraph.paragraph_format.left_indent = Cm(1.25)
        paragraph.paragraph_format.first_line_indent = Cm(-0.5)
        paragraph.paragraph_format.line_spacing = 1.5
        paragraph.paragraph_format.space_after = Pt(0)
        run = paragraph.add_run("- " + item)
        set_run_font(run)


def add_caption(doc, text):
    paragraph = doc.add_paragraph()
    paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
    paragraph.paragraph_format.space_after = Pt(6)
    run = paragraph.add_run(text)
    set_run_font(run, size=12)


def add_table(doc, headers, rows):
    table = doc.add_table(rows=1, cols=len(headers))
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.style = "Table Grid"
    hdr_cells = table.rows[0].cells
    for cell, header in zip(hdr_cells, headers):
        cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
        paragraph = cell.paragraphs[0]
        paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
        run = paragraph.add_run(header)
        set_run_font(run, size=12, bold=True)
    for row in rows:
        cells = table.add_row().cells
        for cell, value in zip(cells, row):
            cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
            paragraph = cell.paragraphs[0]
            paragraph.alignment = WD_ALIGN_PARAGRAPH.LEFT
            run = paragraph.add_run(str(value))
            set_run_font(run, size=12)
    return table


def capture_screenshots():
    from app import AdmissionApp

    SCREEN_DIR.mkdir(exist_ok=True)
    app = AdmissionApp()
    app.geometry("1180x760+80+40")
    app.update()

    model = create_model(hidden_size=16)
    history, test_records = model.train(app.records, epochs=160, learning_rate=0.08)
    app.model = model
    app._log("")
    app._log("Пример журнала обучения для отчета:")
    for row in history:
        app._log(
            "Эпоха {epoch:4d}: ошибка={loss:.4f}, точность обучения={train_accuracy:.1%}, "
            "точность проверки={test_accuracy:.1%}".format(**row)
        )
    app._log(f"Проверочная выборка: {len(test_records)} записей.")

    def grab(name):
        app.lift()
        app.update()
        time.sleep(0.5)
        x = app.winfo_rootx()
        y = app.winfo_rooty()
        width = app.winfo_width()
        height = app.winfo_height()
        image = ImageGrab.grab((x, y, x + width, y + height))
        path = SCREEN_DIR / name
        image.save(path)
        return path

    app.notebook.select(app.train_tab)
    train_path = grab("01_training.png")

    app.notebook.select(app.predict_tab)
    app.predict()
    predict_path = grab("02_prediction.png")

    app.notebook.select(app.data_tab)
    data_path = grab("03_dataset.png")

    app.destroy()
    return train_path, predict_path, data_path


def dataset_stats():
    records = load_csv(PROJECT_DIR / "applicants_demo.csv")
    class_counts = Counter(index_to_result(record["result"]) for record in records)
    specialty_counts = Counter(record["specialty"] for record in records)

    model = create_model(hidden_size=16)
    history, test_records = model.train(records, epochs=700, learning_rate=0.08)
    return records, class_counts, specialty_counts, history[-1], len(test_records)


def build_report():
    screenshots = capture_screenshots()
    records, class_counts, specialty_counts, final_metrics, test_count = dataset_stats()

    doc = Document()
    section = doc.sections[0]
    section.top_margin = Cm(2)
    section.bottom_margin = Cm(2)
    section.left_margin = Cm(3)
    section.right_margin = Cm(1.5)

    styles = doc.styles
    styles["Normal"].font.name = "Times New Roman"
    styles["Normal"].font.size = Pt(14)

    add_paragraph(doc, "Федеральное государственное бюджетное образовательное учреждение", WD_ALIGN_PARAGRAPH.CENTER, first_line=False)
    add_paragraph(doc, "высшего образования", WD_ALIGN_PARAGRAPH.CENTER, first_line=False)
    add_paragraph(doc, "«Саратовский государственный технический университет", WD_ALIGN_PARAGRAPH.CENTER, first_line=False)
    add_paragraph(doc, "имени Гагарина Ю. А.»", WD_ALIGN_PARAGRAPH.CENTER, first_line=False)
    add_paragraph(doc, "", first_line=False)
    add_paragraph(doc, "КУРСОВАЯ РАБОТА", WD_ALIGN_PARAGRAPH.CENTER, size=16, bold=True, first_line=False)
    add_paragraph(doc, "по дисциплине «Компьютерные методы моделирования искусственных нейронных сетей»", WD_ALIGN_PARAGRAPH.CENTER, first_line=False)
    add_paragraph(doc, "на тему", WD_ALIGN_PARAGRAPH.CENTER, first_line=False)
    add_paragraph(
        doc,
        "«Разработка нейросетевой экспертной системы прогнозирования вероятности поступления абитуриента после 9 класса в техникум»",
        WD_ALIGN_PARAGRAPH.CENTER,
        bold=True,
        first_line=False,
    )
    for _ in range(6):
        add_paragraph(doc, "", first_line=False)
    add_paragraph(doc, "Выполнил студент группы __________________", first_line=False)
    add_paragraph(doc, "_________________________________________", first_line=False)
    add_paragraph(doc, "Руководитель: ___________________________", first_line=False)
    for _ in range(4):
        add_paragraph(doc, "", first_line=False)
    add_paragraph(doc, "Саратов 2026", WD_ALIGN_PARAGRAPH.CENTER, first_line=False)
    doc.add_page_break()

    add_heading(doc, "ЗАДАНИЕ")
    add_paragraph(
        doc,
        "В рамках курсовой работы необходимо разработать прикладную систему принятия решений, основанную на искусственной нейронной сети.",
    )
    add_paragraph(
        doc,
        "Разрабатываемая система должна решать реальную прикладную задачу, формализуемую как задачу классификации. "
        "Пользовательский интерфейс должен предоставлять возможность обучать нейронную сеть, подавать ей входные данные и получать результат работы модели.",
    )
    add_paragraph(
        doc,
        "В данной работе выбрана задача прогнозирования вероятности поступления абитуриента после 9 класса в ГАПОУ СО «Новоузенский агротехнологический техникум». "
        "Результатом работы системы является один из трех классов: низкая, средняя или высокая вероятность поступления.",
    )
    doc.add_page_break()

    add_heading(doc, "Оглавление")
    toc_items = [
        "1. Описание предметной области и решаемой прикладной задачи",
        "2. Обоснование использования технологий машинного обучения",
        "3. Список входных и выходных факторов системы",
        "4. Описание использованного для обучения датасета",
        "5. Описание выбранной нейросетевой архитектуры",
        "6. Краткое описание выбранных средств разработки",
        "7. Разработка программного обеспечения",
        "8. Разработка интерфейса программного обеспечения",
        "9. Описание процесса и результатов обучения",
        "10. Вывод",
        "11. Список источников",
    ]
    for item in toc_items:
        add_paragraph(doc, item, first_line=False)
    doc.add_page_break()

    add_heading(doc, "1. Описание предметной области и решаемой прикладной задачи")
    add_paragraph(
        doc,
        "Приемная кампания учреждения среднего профессионального образования связана с обработкой большого количества заявлений абитуриентов. "
        "После окончания 9 класса поступающие выбирают специальность, форму обучения и подают документы на конкурс. "
        "Решение о зачислении зависит от сочетания нескольких факторов: среднего балла аттестата, оценок по важным предметам, количества бюджетных мест, популярности направления, конкурса и проходных баллов прошлых лет.",
    )
    add_paragraph(
        doc,
        "Объектом исследования является процесс предварительной оценки шансов абитуриента на поступление. "
        "Предметом исследования является нейросетевая модель, которая классифицирует заявление абитуриента по степени вероятности поступления.",
    )
    add_paragraph(
        doc,
        "В качестве предметной области выбран ГАПОУ СО «Новоузенский агротехнологический техникум». "
        "На официальной странице приемной кампании 2026/2027 учебного года указаны направления подготовки на базе основного общего образования: ветеринария, разработка и управление программным обеспечением, ремонт и обслуживание автомобилей, эксплуатация и ремонт сельскохозяйственной техники, поварское и кондитерское дело, экономика и бухгалтерский учет.",
    )

    add_heading(doc, "2. Обоснование использования технологий машинного обучения")
    add_paragraph(
        doc,
        "Задача прогнозирования поступления не сводится к одному простому правилу. Даже если средний балл абитуриента выше проходного балла прошлого года, итоговая вероятность зависит от конкурса на выбранную специальность, количества мест, формы обучения, наличия льгот и достижений. "
        "Классические правила могут дать грубую оценку, но плохо учитывают взаимное влияние факторов.",
    )
    add_paragraph(
        doc,
        "Нейронная сеть позволяет выявлять скрытые зависимости между входными признаками и итоговым классом. "
        "Так как для каждой записи известен правильный результат, задача относится к обучению с учителем и формализуется как многоклассовая классификация.",
    )

    add_heading(doc, "3. Список входных и выходных факторов системы")
    add_paragraph(doc, "Входными факторами системы являются следующие признаки абитуриента и выбранного направления:")
    add_bullets(
        doc,
        [
            "средний балл аттестата;",
            "оценка по математике;",
            "оценка по русскому языку;",
            "оценка по профильному предмету;",
            "выбранная специальность;",
            "форма обучения;",
            "количество мест;",
            "конкурс, человек на место;",
            "проходной балл прошлого года;",
            "наличие льготы;",
            "наличие олимпиадного или иного значимого достижения.",
        ],
    )
    add_paragraph(
        doc,
        "Выходным фактором является класс прогноза: низкая, средняя или высокая вероятность поступления. "
        "Также программа выводит вероятности по каждому классу в процентах и текстовую рекомендацию для абитуриента.",
    )

    add_heading(doc, "4. Описание использованного для обучения датасета")
    add_paragraph(
        doc,
        f"Для демонстрации работы системы сформирован CSV-набор данных applicants_demo.csv, содержащий {len(records)} записей. "
        "Структура набора данных соответствует информации, которая может храниться в приемной комиссии: баллы, выбранное направление, форма обучения, конкурс, количество мест и итоговый класс.",
    )
    add_paragraph(
        doc,
        "Список специальностей и количество мест взяты с официальной страницы приемной кампании ГАПОУ СО «Новоузенский агротехнологический техникум». "
        "Для очных бюджетных направлений в демонстрационных данных используется 25 мест, для заочной специальности «Экономика и бухгалтерский учет (по отраслям)» - 15 мест.",
    )
    add_table(
        doc,
        ["Специальность", "Количество записей"],
        [[specialty, specialty_counts[specialty]] for specialty in SPECIALTIES],
    )
    add_caption(doc, "Таблица 1 - Распределение записей по специальностям")
    add_table(
        doc,
        ["Класс результата", "Количество записей"],
        [[label, class_counts[label]] for label in CLASSES],
    )
    add_caption(doc, "Таблица 2 - Распределение записей по классам")

    add_heading(doc, "5. Описание выбранной нейросетевой архитектуры")
    add_paragraph(
        doc,
        "Для решения задачи реализован многослойный перцептрон. Входной слой получает нормализованные числовые признаки и one-hot представление категориальных признаков. "
        "Скрытый слой содержит 16 нейронов. В скрытом слое используется сигмоидальная функция активации. Выходной слой содержит 3 нейрона, соответствующих классам прогноза.",
    )
    add_paragraph(
        doc,
        "На выходном слое используется функция softmax, которая преобразует выходные значения сети в вероятности классов. "
        "Обучение выполняется методом стохастического градиентного спуска с обратным распространением ошибки. Функцией ошибки является кросс-энтропия.",
    )

    add_heading(doc, "6. Краткое описание выбранных средств разработки")
    add_paragraph(
        doc,
        "Программа разработана на языке Python. Для графического интерфейса используется стандартная библиотека Tkinter. "
        "Внешний фреймворк машинного обучения не применялся: нейросетевое ядро реализовано самостоятельно, что допускается заданием на курсовую работу.",
    )
    add_paragraph(
        doc,
        "Использование собственного ядра позволяет показать основные этапы работы нейронной сети: нормализацию входов, прямое распространение сигнала, вычисление ошибки, обратное распространение и обновление весов.",
    )

    add_heading(doc, "7. Разработка программного обеспечения")
    add_paragraph(
        doc,
        "Программное обеспечение разделено на несколько файлов. Файл admission_model.py содержит подготовку данных, кодирование признаков, генерацию демонстрационного датасета, обучение и сохранение модели. "
        "Файл app.py содержит графический интерфейс пользователя. Файл make_demo_csv.py позволяет заново сформировать демонстрационный CSV-набор данных.",
    )
    add_paragraph(doc, "Архитектура приложения может быть представлена следующим образом:")
    add_table(
        doc,
        ["Модуль", "Назначение"],
        [
            ["app.py", "Графический интерфейс, ввод данных, запуск обучения, вывод прогноза"],
            ["admission_model.py", "Нормализация данных, нейросетевая модель, обучение, прогнозирование"],
            ["applicants_demo.csv", "Демонстрационный набор данных для обучения"],
            ["make_demo_csv.py", "Создание демонстрационного набора данных"],
        ],
    )
    add_caption(doc, "Таблица 3 - Основные компоненты программы")
    add_paragraph(
        doc,
        "Класс AdmissionNeuralNetwork реализует веса входного и скрытого слоев, прямой проход сети, метод predict для получения прогноза и метод train для обучения модели. "
        "Класс AdmissionApp отвечает за создание окон, обработку действий пользователя и отображение результата.",
    )

    add_heading(doc, "8. Разработка интерфейса программного обеспечения")
    add_paragraph(
        doc,
        "Интерфейс программы состоит из трех вкладок: «Обучение», «Прогноз» и «Данные». "
        "Такое разделение позволяет пользователю последовательно выполнить основные действия: подготовить набор данных, обучить модель, затем получить прогноз для конкретного абитуриента.",
    )
    for idx, (path, caption) in enumerate(
        [
            (screenshots[0], "Рисунок 1 - Вкладка обучения нейронной сети"),
            (screenshots[1], "Рисунок 2 - Вкладка прогноза для абитуриента"),
            (screenshots[2], "Рисунок 3 - Просмотр демонстрационного набора данных"),
        ],
        start=1,
    ):
        paragraph = doc.add_paragraph()
        paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
        run = paragraph.add_run()
        run.add_picture(str(path), width=Inches(6.2))
        add_caption(doc, caption)
    add_paragraph(
        doc,
        "На вкладке «Прогноз» пользователь вводит средний балл аттестата, оценки, специальность, форму обучения и дополнительные параметры. "
        "После нажатия кнопки программа выводит итоговый класс, вероятности по классам и рекомендацию.",
    )

    add_heading(doc, "9. Описание процесса и результатов обучения")
    add_paragraph(
        doc,
        "Для обучения использовался демонстрационный набор из 360 записей. Данные были разделены на обучающую и проверочную выборки в соотношении 80/20. "
        f"Проверочная выборка составила {test_count} записи. Количество эпох обучения - 700, скорость обучения - 0,08, количество нейронов скрытого слоя - 16.",
    )
    add_paragraph(
        doc,
        "По результатам обучения значение функции ошибки на последней эпохе составило "
        f"{final_metrics['loss']:.4f}. Точность на обучающей выборке составила {final_metrics['train_accuracy']:.1%}, "
        f"точность на проверочной выборке - {final_metrics['test_accuracy']:.1%}. "
        "Полученный результат показывает, что модель усвоила зависимость между входными факторами и классом прогноза, однако для практического применения необходимо заменить демонстрационный датасет реальными анонимизированными данными приемной комиссии.",
    )
    add_table(
        doc,
        ["Параметр", "Значение"],
        [
            ["Количество записей", len(records)],
            ["Эпохи обучения", 700],
            ["Скорость обучения", "0,08"],
            ["Нейроны скрытого слоя", 16],
            ["Точность обучения", f"{final_metrics['train_accuracy']:.1%}"],
            ["Точность проверки", f"{final_metrics['test_accuracy']:.1%}"],
        ],
    )
    add_caption(doc, "Таблица 4 - Итоговые параметры и результаты обучения")

    add_heading(doc, "10. Вывод")
    add_paragraph(
        doc,
        "В ходе курсовой работы была разработана прикладная нейросетевая экспертная система для прогнозирования вероятности поступления абитуриента после 9 класса в техникум. "
        "Система решает задачу многоклассовой классификации и выдает один из трех классов вероятности поступления.",
    )
    add_paragraph(
        doc,
        "Разработанная программа содержит графический интерфейс, поддерживает загрузку CSV-данных, обучение нейросети, сохранение и загрузку модели, а также получение прогноза по данным конкретного абитуриента. "
        "Поставленная цель курсовой работы достигнута.",
    )

    add_heading(doc, "11. Список источников")
    sources = [
        "Официальный сайт ГАПОУ СО «Новоузенский агротехнологический техникум». URL: https://novagroteh.ucoz.ru/",
        "Раздел «Приемная кампания 2026» ГАПОУ СО «Новоузенский агротехнологический техникум». URL: https://novagroteh.ucoz.ru/index/priemnaja_kampanija_2025/0-235",
        "Документация Python. URL: https://docs.python.org/3/",
        "Документация Tkinter. URL: https://docs.python.org/3/library/tkinter.html",
        "Книга «Нейронные сети». URL: https://neuralnet.info/book/",
    ]
    for index, source in enumerate(sources, start=1):
        add_paragraph(doc, f"{index}. {source}", first_line=False)

    doc.save(REPORT_PATH)
    print(REPORT_PATH)


if __name__ == "__main__":
    build_report()
