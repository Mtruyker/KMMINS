using System.Collections.ObjectModel;
using System.ComponentModel.DataAnnotations;
using System.Globalization;
using System.IO;
using System.Linq;
using AdmissionPredictorCSharp.Models;
using AdmissionPredictorCSharp.Services;
using Avalonia.Platform.Storage;
using CommunityToolkit.Mvvm.ComponentModel;
using CommunityToolkit.Mvvm.Input;

namespace AdmissionPredictorCSharp.ViewModels;

public partial class MainViewModel : ObservableValidator
{
    public IDialogService? DialogService { get; set; }
    private AdmissionNeuralNetwork? _model;

    [ObservableProperty]
    private ObservableCollection<ApplicantRecord> _records = new();

    [ObservableProperty]
    private string _logText = string.Empty;

    [ObservableProperty]
    private bool _isBusy;

    // Training Parameters
    [ObservableProperty] private int _epochs = 700;
    [ObservableProperty] private int _hiddenLayers = 16;
    [ObservableProperty] private double _learningRate = 0.08;

    // Applicant Data
    [ObservableProperty]
    [Range(3.0, 5.0, ErrorMessage = "Балл от 3.0 до 5.0")]
    private double _avgCertificate = 4.1;

    [ObservableProperty] 
    [Range(2, 5, ErrorMessage = "Оценка от 2 до 5")]
    private int _mathGrade = 4;

    [ObservableProperty] 
    [Range(2, 5, ErrorMessage = "Оценка от 2 до 5")]
    private int _russianGrade = 4;

    [ObservableProperty] 
    [Range(2, 5, ErrorMessage = "Оценка от 2 до 5")]
    private int _profileGrade = 4;

    [ObservableProperty] 
    [Required(ErrorMessage = "Выберите специальность")]
    private string _selectedSpecialty = string.Empty;

    [ObservableProperty] 
    [Required(ErrorMessage = "Выберите форму")]
    private string _selectedForm = string.Empty;

    [ObservableProperty] 
    [Range(10, 120, ErrorMessage = "От 10 до 120")]
    private int _places = 25;

    [ObservableProperty] 
    [Range(1.0, 8.0, ErrorMessage = "От 1.0 до 8.0")]
    private double _competition = 3.6;

    [ObservableProperty] 
    [Range(3.0, 5.0, ErrorMessage = "Балл от 3.0 до 5.0")]
    private double _passScore = 4.05;
    
    [ObservableProperty] private bool _hasBenefit;
    [ObservableProperty] private bool _hasOlympiad;

    // Results
    [ObservableProperty] private string _resultHeader = "Сначала обучите или загрузите модель.";
    [ObservableProperty] private string _probabilityText = string.Empty;
    [ObservableProperty] private string _recommendationText = "Здесь появится пояснение прогноза.";

    // Collections for UI
    public string[] Specialties => AdmissionConstants.Specialties;
    [ObservableProperty] private string[] _forms = Array.Empty<string>();

    public MainViewModel()
    {
        ErrorsChanged += (_, _) => PredictCommand.NotifyCanExecuteChanged();
        
        SelectedSpecialty = AdmissionConstants.Specialties.FirstOrDefault() ?? string.Empty;
        LoadDemoData();
        AppendLog("Загружен демонстрационный набор данных: 360 записей.");
        
        ValidateAllProperties();
    }

    partial void OnSelectedSpecialtyChanged(string value)
    {
        if (AdmissionConstants.SpecialtyParams.TryGetValue(value, out var parameters))
        {
            Forms = parameters.Forms;
            SelectedForm = Forms.FirstOrDefault() ?? string.Empty;
            Places = parameters.Places;
            Competition = parameters.Competition;
            PassScore = parameters.PassScore;
        }
        ValidateProperty(SelectedForm, nameof(SelectedForm));
    }

    [RelayCommand(CanExecute = nameof(IsNotBusy))]
    private async Task TrainAsync()
    {
        if (DialogService is null || Records.Count < 20)
        {
            await (DialogService?.ShowMessageAsync("Недостаточно данных", "Для обучения нужно хотя бы 20 записей.") ?? Task.CompletedTask);
            return;
        }

        IsBusy = true;
        try
        {
            var snapshot = Records.ToList();
            AppendLog("");
            AppendLog($"Начато обучение: записей {snapshot.Count}, эпох {Epochs}.");

            var model = AdmissionDataService.CreateModel(HiddenLayers);
            var result = await Task.Run(() => model.Train(snapshot, Epochs, LearningRate));
            _model = model;

            foreach (var row in result.History)
            {
                AppendLog(
                    $"Эпоха {row.Epoch,4}: ошибка={row.Loss:0.0000}, " +
                    $"точность обучения={row.TrainAccuracy:P1}, точность проверки={row.TestAccuracy:P1}");
            }

            AppendLog($"Обучение завершено. Проверочная выборка: {result.TestRecords.Count} записей.");
            await DialogService.ShowMessageAsync("Готово", "Нейросеть обучена.");
        }
        catch (Exception error)
        {
            await (DialogService?.ShowMessageAsync("Ошибка обучения", error.Message) ?? Task.CompletedTask);
        }
        finally
        {
            IsBusy = false;
        }
    }

    [RelayCommand(CanExecute = nameof(CanPredict))]
    private async Task PredictAsync()
    {
        IsBusy = true;
        try
        {
            if (_model is null)
            {
                var snapshot = Records.ToList();
                var model = AdmissionDataService.CreateModel(HiddenLayers);
                await Task.Run(() => model.Train(snapshot, 500, LearningRate));
                _model = model;
                AppendLog("Модель была автоматически обучена на текущем наборе данных.");
            }

            var record = BuildInputRecord();
            AdmissionDataService.ValidateRecord(record);
            var prediction = _model.Predict(record);

            ResultHeader = Capitalize(AdmissionConstants.IndexToResult(prediction.ClassIndex));
            ProbabilityText =
                $"Низкая: {prediction.Probabilities[0]:P1}   " +
                $"Средняя: {prediction.Probabilities[1]:P1}   " +
                $"Высокая: {prediction.Probabilities[2]:P1}";
            RecommendationText = BuildRecommendation(record, prediction);
        }
        catch (Exception error)
        {
            await (DialogService?.ShowMessageAsync("Ошибка прогноза", error.Message) ?? Task.CompletedTask);
        }
        finally
        {
            IsBusy = false;
        }
    }

    private bool CanPredict() => IsNotBusy() && !HasErrors;

    [RelayCommand(CanExecute = nameof(IsNotBusy))]
    private void GenerateData()
    {
        LoadDemoData();
        _model = null;
        AppendLog("Сгенерирован новый демонстрационный набор данных.");
    }
    
    [RelayCommand(CanExecute = nameof(IsNotBusy))]
    private async Task LoadCsvAsync()
    {
        if (DialogService is null) return;
        var options = new FilePickerOpenOptions
        {
            Title = "Выберите CSV с данными абитуриентов",
            AllowMultiple = false,
            FileTypeFilter = [new FilePickerFileType("CSV files") { Patterns = ["*.csv"] }]
        };
        var file = (await DialogService.OpenFilePickerAsync(options))?.FirstOrDefault();
        if (file is null) return;

        try
        {
            await using var stream = await file.OpenReadAsync();
            using var reader = new StreamReader(stream);
            var content = await reader.ReadToEndAsync();
            Records = new ObservableCollection<ApplicantRecord>(AdmissionDataService.LoadCsv(content));
            _model = null;
            AppendLog($"Загружен CSV: {file.Name}. Записей: {Records.Count}.");
        }
        catch (Exception error)
        {
            await DialogService.ShowMessageAsync("Ошибка загрузки", error.Message);
        }
    }

    [RelayCommand(CanExecute = nameof(IsNotBusy))]
    private async Task SaveCsvAsync()
    {
        if (DialogService is null) return;
        var options = new FilePickerSaveOptions
        {
            Title = "Сохранить демонстрационный CSV",
            SuggestedFileName = "applicants_demo.csv",
            DefaultExtension = "csv",
            FileTypeChoices = [new FilePickerFileType("CSV files") { Patterns = ["*.csv"] }]
        };
        var file = await DialogService.SaveFilePickerAsync(options);
        if (file is null) return;

        try
        {
            var content = AdmissionDataService.SaveCsv(Records.ToList());
            await using var stream = await file.OpenWriteAsync();
            await using var writer = new StreamWriter(stream);
            await writer.WriteAsync(content);
            AppendLog($"CSV сохранен: {file.Name}.");
        }
        catch (Exception error)
        {
            await DialogService.ShowMessageAsync("Ошибка сохранения", error.Message);
        }
    }

    [RelayCommand(CanExecute = nameof(IsNotBusy))]
    private async Task SaveModelAsync()
    {
        if (DialogService is null) return;
        if (_model is null)
        {
            await DialogService.ShowMessageAsync("Нет модели", "Сначала обучите нейросеть.");
            return;
        }

        var options = new FilePickerSaveOptions
        {
            Title = "Сохранить модель",
            SuggestedFileName = "admission_model.json",
            DefaultExtension = "json",
            FileTypeChoices = [new FilePickerFileType("JSON files") { Patterns = ["*.json"] }]
        };
        var file = await DialogService.SaveFilePickerAsync(options);
        if (file is null) return;

        try
        {
            await using var stream = await file.OpenWriteAsync();
            await _model.SaveAsync(stream);
            AppendLog($"Модель сохранена: {file.Name}.");
        }
        catch (Exception error)
        {
            await DialogService.ShowMessageAsync("Ошибка сохранения", error.Message);
        }
    }

    [RelayCommand(CanExecute = nameof(IsNotBusy))]
    private async Task LoadModelAsync()
    {
        if (DialogService is null) return;
        var options = new FilePickerOpenOptions
        {
            Title = "Загрузить модель",
            AllowMultiple = false,
            FileTypeFilter = [new FilePickerFileType("JSON files") { Patterns = ["*.json"] }]
        };
        var file = (await DialogService.OpenFilePickerAsync(options))?.FirstOrDefault();
        if (file is null) return;
        
        try
        {
            await using var stream = await file.OpenReadAsync();
            _model = await AdmissionNeuralNetwork.LoadAsync(stream);
            AppendLog($"Модель загружена: {file.Name}.");
        }
        catch (Exception error)
        {
            await DialogService.ShowMessageAsync("Ошибка загрузки", error.Message);
        }
    }

    public void LoadRecordsFromCsv(string content)
    {
        Records = new ObservableCollection<ApplicantRecord>(AdmissionDataService.LoadCsv(content));
        _model = null;
        AppendLog($"Загружен CSV. Записей: {Records.Count}.");
    }

    public string GetRecordsForCsv()
    {
        AppendLog("CSV подготовлен к сохранению.");
        return AdmissionDataService.SaveCsv(Records.ToList());
    }

    public AdmissionNeuralNetwork? GetModel() => _model;

    public void SetModel(AdmissionNeuralNetwork model)
    {
        _model = model;
        AppendLog("Модель загружена.");
    }

    private bool IsNotBusy() => !IsBusy;

    private void LoadDemoData()
    {
        var records = AdmissionDataService.GenerateDemoDataset();
        Records = new ObservableCollection<ApplicantRecord>(records);
    }
    
    private ApplicantRecord BuildInputRecord()
    {
        return new ApplicantRecord
        {
            AvgCertificate = AvgCertificate,
            MathGrade = MathGrade,
            RussianGrade = RussianGrade,
            ProfileGrade = ProfileGrade,
            Specialty = SelectedSpecialty,
            EducationForm = SelectedForm,
            Places = Places,
            Competition = Competition,
            PreviousPassScore = PassScore,
            Benefit = HasBenefit ? 1 : 0,
            Olympiad = HasOlympiad ? 1 : 0
        };
    }

    private void AppendLog(string message)
    {
        LogText += (string.IsNullOrEmpty(LogText) ? "" : Environment.NewLine) + message;
    }

    private static string Capitalize(string value) =>
        string.IsNullOrEmpty(value) ? value : char.ToUpper(value[0], CultureInfo.CurrentCulture) + value[1..];

    private static string BuildRecommendation(ApplicantRecord record, PredictionResult prediction)
    {
        var strongest = prediction.Probabilities.Max();
        var lines = new List<string>
        {
            $"Выбранное направление: {record.Specialty}.",
            $"Форма обучения: {record.EducationForm}.",
            $"Уверенность модели по выбранному классу: {strongest:P1}.",
            ""
        };

        if (prediction.ClassIndex == 2)
        {
            lines.Add("Рекомендация: шансы хорошие, можно подавать заявление на выбранную специальность.");
        }
        else if (prediction.ClassIndex == 1)
        {
            lines.Add("Рекомендация: шансы средние. Желательно рассмотреть дополнительную специальность с меньшим конкурсом.");
        }
        else
        {
            lines.Add("Рекомендация: риск непоступления высокий. Стоит выбрать платную форму или направление с меньшим проходным баллом.");
        }

        if (record.AvgCertificate < record.PreviousPassScore)
        {
            lines.Add("Средний балл ниже проходного балла прошлого года, это снижает прогноз.");
        }

        if (record.Competition > 5)
        {
            lines.Add("Высокий конкурс на место заметно повышает риск.");
        }

        if (record.Benefit == 1 || record.Olympiad == 1)
        {
            lines.Add("Льготы или достижения улучшают прогноз модели.");
        }

        return string.Join(Environment.NewLine, lines);
    }
}
