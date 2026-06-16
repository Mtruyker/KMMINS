using Avalonia.Platform.Storage;

namespace AdmissionPredictorCSharp.Services;

public interface IDialogService
{
    Task ShowMessageAsync(string title, string message);
    Task<IReadOnlyList<IStorageFile>?> OpenFilePickerAsync(FilePickerOpenOptions options);
    Task<IStorageFile?> SaveFilePickerAsync(FilePickerSaveOptions options);
}
