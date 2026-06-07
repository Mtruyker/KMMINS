from admission_model import generate_demo_dataset, save_csv


if __name__ == "__main__":
    save_csv("applicants_demo.csv", generate_demo_dataset())
    print("Файл applicants_demo.csv создан.")
