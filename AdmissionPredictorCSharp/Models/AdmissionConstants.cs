using System.Globalization;

namespace AdmissionPredictorCSharp.Models;

public sealed record SpecialtyInfo(double Difficulty, double Competition, double PassScore, int Places, string[] Forms);

public static class AdmissionConstants
{
    public static readonly string[] Specialties =
    [
        "Ветеринария",
        "Разработка и управление программным обеспечением",
        "Мастер по ремонту и обслуживанию автомобилей",
        "Эксплуатация и ремонт сельскохозяйственной техники и оборудования",
        "Поварское и кондитерское дело",
        "Экономика и бухгалтерский учет (по отраслям)"
    ];

    public static readonly string[] Forms = ["Бюджет", "Платно", "Заочная бюджет"];

    public static readonly Dictionary<string, SpecialtyInfo> SpecialtyParams = new()
    {
        ["Ветеринария"] = new(0.17, 3.6, 4.05, 25, ["Бюджет", "Платно"]),
        ["Разработка и управление программным обеспечением"] = new(0.25, 4.9, 4.30, 25, ["Бюджет", "Платно"]),
        ["Мастер по ремонту и обслуживанию автомобилей"] = new(0.11, 3.4, 3.80, 25, ["Бюджет", "Платно"]),
        ["Эксплуатация и ремонт сельскохозяйственной техники и оборудования"] = new(0.14, 3.8, 3.95, 25, ["Бюджет", "Платно"]),
        ["Поварское и кондитерское дело"] = new(0.13, 4.2, 4.00, 25, ["Бюджет", "Платно"]),
        ["Экономика и бухгалтерский учет (по отраслям)"] = new(0.08, 3.1, 3.75, 15, ["Заочная бюджет", "Платно"])
    };

    public static readonly string[] Classes =
    [
        "низкая вероятность поступления",
        "средняя вероятность поступления",
        "высокая вероятность поступления"
    ];

    public static readonly string[] CsvColumns =
    [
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
        "result"
    ];

    public static readonly Dictionary<string, (double Low, double High)> NumericRanges = new()
    {
        ["avg_certificate"] = (3.0, 5.0),
        ["math_grade"] = (2.0, 5.0),
        ["russian_grade"] = (2.0, 5.0),
        ["profile_grade"] = (2.0, 5.0),
        ["places"] = (10.0, 120.0),
        ["competition"] = (1.0, 8.0),
        ["previous_pass_score"] = (3.0, 5.0),
        ["benefit"] = (0.0, 1.0),
        ["olympiad"] = (0.0, 1.0)
    };

    public static string IndexToResult(int index) => Classes[index];

    public static int ResultToIndex(object result)
    {
        if (result is int index) return index;
        
        var text = Convert.ToString(result, CultureInfo.InvariantCulture)?.Trim().ToLowerInvariant() ?? string.Empty;
        if (text is "0" or "low" or "низкая" or "не поступит") return 0;
        if (text is "1" or "medium" or "средняя" or "резерв") return 1;
        if (text is "2" or "high" or "высокая" or "поступит") return 2;

        for (var i = 0; i < Classes.Length; i++)
        {
            if (text == Classes[i]) return i;
        }

        throw new InvalidOperationException($"Неизвестный класс результата: {result}");
    }
}
