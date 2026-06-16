using Avalonia.Controls;
using Avalonia.Interactivity;
using Avalonia.Platform.Storage;
using AdmissionPredictorCSharp.Models;
using AdmissionPredictorCSharp.Services;
using AdmissionPredictorCSharp.ViewModels;

namespace AdmissionPredictorCSharp.Views;

public partial class MainWindow : Window
{
    private readonly MainViewModel _viewModel;

    public MainWindow()
    {
        InitializeComponent();
        _viewModel = new MainViewModel();
        _viewModel.DialogService = new WindowDialogService(this);
        DataContext = _viewModel;
    }
    
    private async void LoadCsvButton_OnClick(object? sender, RoutedEventArgs e)
    {
        var file = await GetFileFromPicker("Выберите CSV с данными абитуриентов", "csv");
        if (file is null) return;
        try
        {
            var content = await ReadFileContent(file);
            _viewModel.LoadRecordsFromCsv(content);
        }
        catch (Exception error) { await ShowMessage("Ошибка загрузки", error.Message); }
    }

    private async void SaveCsvButton_OnClick(object? sender, RoutedEventArgs e)
    {
        var file = await GetSaveFilePicker("Сохранить демонстрационный CSV", "applicants_demo.csv", "csv");
        if (file is null) return;
        try
        {
            var content = _viewModel.GetRecordsForCsv();
            await WriteFileContent(file, content);
        }
        catch (Exception error) { await ShowMessage("Ошибка сохранения", error.Message); }
    }

    private async void SaveModelButton_OnClick(object? sender, RoutedEventArgs e)
    {
        if (_viewModel.GetModel() is not { } model)
        {
            await ShowMessage("Нет модели", "Сначала обучите нейросеть.");
            return;
        }
        var file = await GetSaveFilePicker("Сохранить модель", "admission_model.json", "json");
        if (file is null) return;
        try
        {
            await using var stream = await file.OpenWriteAsync();
            await model.SaveAsync(stream);
        }
        catch (Exception error) { await ShowMessage("Ошибка сохранения", error.Message); }
    }

    private async void LoadModelButton_OnClick(object? sender, RoutedEventArgs e)
    {
        var file = await GetFileFromPicker("Загрузить модель", "json");
        if (file is null) return;
        try
        {
            await using var stream = await file.OpenReadAsync();
            var model = await AdmissionNeuralNetwork.LoadAsync(stream);
            _viewModel.SetModel(model);
        }
        catch (Exception error) { await ShowMessage("Ошибка загрузки", error.Message); }
    }

    private async Task<IStorageFile?> GetFileFromPicker(string title, string defaultExtension)
    {
        var files = await StorageProvider.OpenFilePickerAsync(new FilePickerOpenOptions
        {
            Title = title,
            AllowMultiple = false,
            FileTypeFilter = [new(defaultExtension) { Patterns = [$"*.{defaultExtension}"] }]
        });
        return files?.FirstOrDefault();
    }

    private Task<IStorageFile?> GetSaveFilePicker(string title, string suggestedFileName, string defaultExtension)
    {
        return StorageProvider.SaveFilePickerAsync(new FilePickerSaveOptions
        {
            Title = title,
            SuggestedFileName = suggestedFileName,
            DefaultExtension = defaultExtension,
            FileTypeChoices = [new(defaultExtension) { Patterns = [$"*.{defaultExtension}"] }]
        });
    }

    private static async Task<string> ReadFileContent(IStorageFile file)
    {
        await using var stream = await file.OpenReadAsync();
        using var reader = new StreamReader(stream);
        return await reader.ReadToEndAsync();
    }

    private static async Task WriteFileContent(IStorageFile file, string content)
    {
        await using var stream = await file.OpenWriteAsync();
        await using var writer = new StreamWriter(stream);
        await writer.WriteAsync(content);
    }

    private async Task ShowMessage(string title, string message)
    {
        var okButton = new Button { Content = "OK", HorizontalAlignment = Avalonia.Layout.HorizontalAlignment.Right, MinWidth = 90 };
        var dialog = new Window
        {
            Title = title,
            Width = 420,
            Height = 190,
            WindowStartupLocation = WindowStartupLocation.CenterOwner,
            CanResize = false,
            Content = new StackPanel
            {
                Margin = new Avalonia.Thickness(18),
                Spacing = 18,
                Children =
                {
                    new TextBlock { Text = message, TextWrapping = Avalonia.Media.TextWrapping.Wrap },
                    okButton
                }
            }
        };
        okButton.Click += (_, _) => dialog.Close();
        await dialog.ShowDialog(this);
    }

    private sealed class WindowDialogService(MainWindow owner) : IDialogService
    {
        public Task ShowMessageAsync(string title, string message) => owner.ShowMessage(title, message);

        public Task<IReadOnlyList<IStorageFile>?> OpenFilePickerAsync(FilePickerOpenOptions options) =>
            owner.StorageProvider.OpenFilePickerAsync(options).ContinueWith(task => (IReadOnlyList<IStorageFile>?)task.Result);

        public Task<IStorageFile?> SaveFilePickerAsync(FilePickerSaveOptions options) =>
            owner.StorageProvider.SaveFilePickerAsync(options);
    }
}
