import csv
import json
import math
import random
from pathlib import Path


SPECIALTIES = [
    "Ветеринария",
    "Разработка и управление программным обеспечением",
    "Мастер по ремонту и обслуживанию автомобилей",
    "Эксплуатация и ремонт сельскохозяйственной техники и оборудования",
    "Поварское и кондитерское дело",
    "Экономика и бухгалтерский учет (по отраслям)",
]

FORMS = ["Бюджет", "Платно", "Заочная бюджет"]

SPECIALTY_PARAMS = {
    "Ветеринария": {
        "difficulty": 0.17,
        "competition": 3.6,
        "pass_score": 4.05,
        "places": 25,
        "forms": ["Бюджет", "Платно"],
    },
    "Разработка и управление программным обеспечением": {
        "difficulty": 0.25,
        "competition": 4.9,
        "pass_score": 4.30,
        "places": 25,
        "forms": ["Бюджет", "Платно"],
    },
    "Мастер по ремонту и обслуживанию автомобилей": {
        "difficulty": 0.11,
        "competition": 3.4,
        "pass_score": 3.80,
        "places": 25,
        "forms": ["Бюджет", "Платно"],
    },
    "Эксплуатация и ремонт сельскохозяйственной техники и оборудования": {
        "difficulty": 0.14,
        "competition": 3.8,
        "pass_score": 3.95,
        "places": 25,
        "forms": ["Бюджет", "Платно"],
    },
    "Поварское и кондитерское дело": {
        "difficulty": 0.13,
        "competition": 4.2,
        "pass_score": 4.00,
        "places": 25,
        "forms": ["Бюджет", "Платно"],
    },
    "Экономика и бухгалтерский учет (по отраслям)": {
        "difficulty": 0.08,
        "competition": 3.1,
        "pass_score": 3.75,
        "places": 15,
        "forms": ["Заочная бюджет", "Платно"],
    },
}

CLASSES = [
    "низкая вероятность поступления",
    "средняя вероятность поступления",
    "высокая вероятность поступления",
]

CSV_COLUMNS = [
    "avg_certificate",
    "math_grade",
    "russian_grade",
    "profile_grade",
    "specialty",
    "education_form",
    "places",
    "competition",
    "previous_pass_score",
    "benefit",
    "olympiad",
    "result",
]

NUMERIC_RANGES = {
    "avg_certificate": (3.0, 5.0),
    "math_grade": (2.0, 5.0),
    "russian_grade": (2.0, 5.0),
    "profile_grade": (2.0, 5.0),
    "places": (10.0, 120.0),
    "competition": (1.0, 8.0),
    "previous_pass_score": (3.0, 5.0),
    "benefit": (0.0, 1.0),
    "olympiad": (0.0, 1.0),
}


def sigmoid(value):
    if value < -60:
        return 0.0
    if value > 60:
        return 1.0
    return 1.0 / (1.0 + math.exp(-value))


def softmax(values):
    max_value = max(values)
    exps = [math.exp(value - max_value) for value in values]
    total = sum(exps)
    return [value / total for value in exps]


def clamp(value, low, high):
    return max(low, min(high, value))


def normalize(value, name):
    low, high = NUMERIC_RANGES[name]
    return (float(value) - low) / (high - low)


def encode_record(record):
    features = []
    for name in NUMERIC_RANGES:
        features.append(normalize(record[name], name))

    for specialty in SPECIALTIES:
        features.append(1.0 if record["specialty"] == specialty else 0.0)

    for form in FORMS:
        features.append(1.0 if record["education_form"] == form else 0.0)

    return features


def result_to_index(result):
    if isinstance(result, int):
        return result
    text = str(result).strip().lower()
    if text in {"0", "low", "низкая", "не поступит"}:
        return 0
    if text in {"1", "medium", "средняя", "резерв"}:
        return 1
    if text in {"2", "high", "высокая", "поступит"}:
        return 2
    for index, label in enumerate(CLASSES):
        if text == label:
            return index
    raise ValueError(f"Неизвестный класс результата: {result}")


def index_to_result(index):
    return CLASSES[int(index)]


def estimate_admission_class(record, rng):
    params = SPECIALTY_PARAMS[record["specialty"]]
    form_bonus = 0.34 if record["education_form"] == "Платно" else 0.0
    form_bonus += 0.12 if record["education_form"] == "Заочная бюджет" else 0.0
    score = (
        record["avg_certificate"] * 0.47
        + record["math_grade"] * 0.10
        + record["russian_grade"] * 0.08
        + record["profile_grade"] * 0.14
        + record["benefit"] * 0.24
        + record["olympiad"] * 0.18
        + form_bonus
        + (record["places"] / 120.0) * 0.12
        - record["previous_pass_score"] * 0.33
        - record["competition"] * 0.09
        - params["difficulty"]
        + rng.uniform(-0.16, 0.16)
    )
    if score < 1.55:
        return 0
    if score < 1.95:
        return 1
    return 2


def generate_demo_dataset(count=360, seed=42):
    rng = random.Random(seed)
    records = []
    for _ in range(count):
        specialty = rng.choice(SPECIALTIES)
        params = SPECIALTY_PARAMS[specialty]
        if params["forms"] == ["Заочная бюджет", "Платно"]:
            form = rng.choices(params["forms"], weights=[0.80, 0.20], k=1)[0]
        else:
            form = rng.choices(params["forms"], weights=[0.86, 0.14], k=1)[0]
        avg = round(clamp(rng.gauss(4.05, 0.48), 3.0, 5.0), 2)
        math = int(clamp(round(rng.gauss(avg, 0.65)), 2, 5))
        russian = int(clamp(round(rng.gauss(avg, 0.55)), 2, 5))
        profile = int(clamp(round(rng.gauss(avg + 0.12, 0.6)), 2, 5))
        competition_base = params["competition"]
        previous_base = params["pass_score"]
        record = {
            "avg_certificate": avg,
            "math_grade": math,
            "russian_grade": russian,
            "profile_grade": profile,
            "specialty": specialty,
            "education_form": form,
            "places": int(clamp(round(rng.gauss(params["places"], 4)), 10, 120)),
            "competition": round(clamp(rng.gauss(competition_base, 1.1), 1.0, 8.0), 2),
            "previous_pass_score": round(clamp(rng.gauss(previous_base, 0.22), 3.0, 5.0), 2),
            "benefit": 1 if rng.random() < 0.08 else 0,
            "olympiad": 1 if rng.random() < 0.07 else 0,
        }
        record["result"] = estimate_admission_class(record, rng)
        records.append(record)
    return records


def load_csv(path):
    records = []
    with open(path, "r", encoding="utf-8-sig", newline="") as file:
        reader = csv.DictReader(file)
        missing = [name for name in CSV_COLUMNS if name not in reader.fieldnames]
        if missing:
            raise ValueError("В CSV отсутствуют столбцы: " + ", ".join(missing))
        for row in reader:
            record = {
                "avg_certificate": float(row["avg_certificate"]),
                "math_grade": int(float(row["math_grade"])),
                "russian_grade": int(float(row["russian_grade"])),
                "profile_grade": int(float(row["profile_grade"])),
                "specialty": row["specialty"],
                "education_form": row["education_form"],
                "places": int(float(row["places"])),
                "competition": float(row["competition"]),
                "previous_pass_score": float(row["previous_pass_score"]),
                "benefit": int(float(row["benefit"])),
                "olympiad": int(float(row["olympiad"])),
                "result": result_to_index(row["result"]),
            }
            validate_record(record)
            records.append(record)
    return records


def save_csv(path, records):
    path = Path(path)
    with open(path, "w", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=CSV_COLUMNS)
        writer.writeheader()
        for record in records:
            row = dict(record)
            row["result"] = index_to_result(row["result"])
            writer.writerow(row)


def validate_record(record):
    if record["specialty"] not in SPECIALTIES:
        raise ValueError(f"Неизвестная специальность: {record['specialty']}")
    if record["education_form"] not in FORMS:
        raise ValueError(f"Неизвестная форма обучения: {record['education_form']}")
    allowed_forms = SPECIALTY_PARAMS[record["specialty"]]["forms"]
    if record["education_form"] not in allowed_forms:
        raise ValueError(
            f"Форма обучения {record['education_form']} не указана для специальности {record['specialty']}"
        )
    for name, (low, high) in NUMERIC_RANGES.items():
        value = float(record[name])
        if value < low or value > high:
            raise ValueError(f"Поле {name} должно быть в диапазоне {low}..{high}")
    return True


def split_dataset(records, test_share=0.2, seed=7):
    shuffled = list(records)
    random.Random(seed).shuffle(shuffled)
    test_count = max(1, int(len(shuffled) * test_share))
    return shuffled[test_count:], shuffled[:test_count]


def build_xy(records):
    inputs = [encode_record(record) for record in records]
    targets = []
    for record in records:
        target = [0.0, 0.0, 0.0]
        target[result_to_index(record["result"])] = 1.0
        targets.append(target)
    return inputs, targets


class AdmissionNeuralNetwork:
    def __init__(self, input_size, hidden_size=16, output_size=3, seed=11):
        rng = random.Random(seed)
        self.input_size = input_size
        self.hidden_size = hidden_size
        self.output_size = output_size
        self.w1 = [
            [rng.uniform(-0.35, 0.35) for _ in range(input_size)]
            for _ in range(hidden_size)
        ]
        self.b1 = [0.0 for _ in range(hidden_size)]
        self.w2 = [
            [rng.uniform(-0.35, 0.35) for _ in range(hidden_size)]
            for _ in range(output_size)
        ]
        self.b2 = [0.0 for _ in range(output_size)]

    def forward(self, inputs):
        hidden_raw = []
        hidden = []
        for j in range(self.hidden_size):
            value = self.b1[j]
            for i in range(self.input_size):
                value += self.w1[j][i] * inputs[i]
            hidden_raw.append(value)
            hidden.append(sigmoid(value))

        output_raw = []
        for k in range(self.output_size):
            value = self.b2[k]
            for j in range(self.hidden_size):
                value += self.w2[k][j] * hidden[j]
            output_raw.append(value)
        probabilities = softmax(output_raw)
        return hidden, probabilities

    def predict_proba(self, record):
        _, probabilities = self.forward(encode_record(record))
        return probabilities

    def predict(self, record):
        probabilities = self.predict_proba(record)
        index = max(range(len(probabilities)), key=lambda i: probabilities[i])
        return index, probabilities

    def train(self, records, epochs=700, learning_rate=0.08, seed=3):
        train_records, test_records = split_dataset(records, seed=seed)
        inputs, targets = build_xy(train_records)
        rng = random.Random(seed)
        history = []

        for epoch in range(1, epochs + 1):
            order = list(range(len(inputs)))
            rng.shuffle(order)
            loss = 0.0

            for row_index in order:
                x = inputs[row_index]
                y = targets[row_index]
                hidden, probabilities = self.forward(x)
                loss -= sum(y[k] * math.log(probabilities[k] + 1e-12) for k in range(self.output_size))

                delta_out = [probabilities[k] - y[k] for k in range(self.output_size)]
                delta_hidden = []
                for j in range(self.hidden_size):
                    error = sum(delta_out[k] * self.w2[k][j] for k in range(self.output_size))
                    delta_hidden.append(error * hidden[j] * (1.0 - hidden[j]))

                for k in range(self.output_size):
                    for j in range(self.hidden_size):
                        self.w2[k][j] -= learning_rate * delta_out[k] * hidden[j]
                    self.b2[k] -= learning_rate * delta_out[k]

                for j in range(self.hidden_size):
                    for i in range(self.input_size):
                        self.w1[j][i] -= learning_rate * delta_hidden[j] * x[i]
                    self.b1[j] -= learning_rate * delta_hidden[j]

            if epoch == 1 or epoch % 50 == 0 or epoch == epochs:
                train_accuracy = self.score(train_records)
                test_accuracy = self.score(test_records)
                history.append(
                    {
                        "epoch": epoch,
                        "loss": loss / len(inputs),
                        "train_accuracy": train_accuracy,
                        "test_accuracy": test_accuracy,
                    }
                )
        return history, test_records

    def score(self, records):
        if not records:
            return 0.0
        correct = 0
        for record in records:
            predicted, _ = self.predict(record)
            if predicted == result_to_index(record["result"]):
                correct += 1
        return correct / len(records)

    def to_dict(self):
        return {
            "input_size": self.input_size,
            "hidden_size": self.hidden_size,
            "output_size": self.output_size,
            "w1": self.w1,
            "b1": self.b1,
            "w2": self.w2,
            "b2": self.b2,
        }

    @classmethod
    def from_dict(cls, data):
        model = cls(data["input_size"], data["hidden_size"], data["output_size"])
        model.w1 = data["w1"]
        model.b1 = data["b1"]
        model.w2 = data["w2"]
        model.b2 = data["b2"]
        return model

    def save(self, path):
        with open(path, "w", encoding="utf-8") as file:
            json.dump(self.to_dict(), file, ensure_ascii=False, indent=2)

    @classmethod
    def load(cls, path):
        with open(path, "r", encoding="utf-8") as file:
            return cls.from_dict(json.load(file))


def create_model(hidden_size=16):
    input_size = len(encode_record(generate_demo_dataset(1)[0]))
    return AdmissionNeuralNetwork(input_size=input_size, hidden_size=hidden_size)
