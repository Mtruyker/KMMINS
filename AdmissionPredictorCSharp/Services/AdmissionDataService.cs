using System.Globalization;
using System.Text;
using AdmissionPredictorCSharp.Models;

namespace AdmissionPredictorCSharp.Services;

public static class AdmissionDataService
{
    public static void ValidateRecord(ApplicantRecord record)
    {
        if (!AdmissionConstants.SpecialtyParams.ContainsKey(record.Specialty))
            throw new InvalidOperationException($"Неизвестная специальность: {record.Specialty}");

        if (!AdmissionConstants.Forms.Contains(record.EducationForm))
            throw new InvalidOperationException($"Неизвестная форма обучения: {record.EducationForm}");

        var allowedForms = AdmissionConstants.SpecialtyParams[record.Specialty].Forms;
        if (!allowedForms.Contains(record.EducationForm))
            throw new InvalidOperationException($"Форма обучения {record.EducationForm} не указана для специальности {record.Specialty}");

        CheckRange("avg_certificate", record.AvgCertificate);
        CheckRange("math_grade", record.MathGrade);
        CheckRange("russian_grade", record.RussianGrade);
        CheckRange("profile_grade", record.ProfileGrade);
        CheckRange("places", record.Places);
        CheckRange("competition", record.Competition);
        CheckRange("previous_pass_score", record.PreviousPassScore);
        CheckRange("benefit", record.Benefit);
        CheckRange("olympiad", record.Olympiad);
    }

    public static double[] EncodeRecord(ApplicantRecord record)
    {
        var features = new List<double>
        {
            Normalize(record.AvgCertificate, "avg_certificate"),
            Normalize(record.MathGrade, "math_grade"),
            Normalize(record.RussianGrade, "russian_grade"),
            Normalize(record.ProfileGrade, "profile_grade"),
            Normalize(record.Places, "places"),
            Normalize(record.Competition, "competition"),
            Normalize(record.PreviousPassScore, "previous_pass_score"),
            Normalize(record.Benefit, "benefit"),
            Normalize(record.Olympiad, "olympiad")
        };

        features.AddRange(AdmissionConstants.Specialties.Select(specialty => record.Specialty == specialty ? 1.0 : 0.0));
        features.AddRange(AdmissionConstants.Forms.Select(form => record.EducationForm == form ? 1.0 : 0.0));
        return features.ToArray();
    }

    public static AdmissionNeuralNetwork CreateModel(int hiddenSize = 16)
    {
        var inputSize = EncodeRecord(GenerateDemoDataset(1)[0]).Length;
        return new AdmissionNeuralNetwork(inputSize, hiddenSize);
    }

    public static List<ApplicantRecord> GenerateDemoDataset(int count = 360, int seed = 42)
    {
        var random = new Random(seed);
        var records = new List<ApplicantRecord>();

        for (var i = 0; i < count; i++)
        {
            var specialty = AdmissionConstants.Specialties[random.Next(AdmissionConstants.Specialties.Length)];
            var parameters = AdmissionConstants.SpecialtyParams[specialty];
            var form = ChooseForm(parameters.Forms, random);
            var average = Math.Round(Clamp(NextGaussian(random, 4.05, 0.48), 3.0, 5.0), 2);

            var record = new ApplicantRecord
            {
                AvgCertificate = average,
                MathGrade = (int)Clamp(Math.Round(NextGaussian(random, average, 0.65)), 2, 5),
                RussianGrade = (int)Clamp(Math.Round(NextGaussian(random, average, 0.55)), 2, 5),
                ProfileGrade = (int)Clamp(Math.Round(NextGaussian(random, average + 0.12, 0.6)), 2, 5),
                Specialty = specialty,
                EducationForm = form,
                Places = (int)Clamp(Math.Round(NextGaussian(random, parameters.Places, 4.0)), 10, 120),
                Competition = Math.Round(Clamp(NextGaussian(random, parameters.Competition, 1.1), 1.0, 8.0), 2),
                PreviousPassScore = Math.Round(Clamp(NextGaussian(random, parameters.PassScore, 0.22), 3.0, 5.0), 2),
                Benefit = random.NextDouble() < 0.08 ? 1 : 0,
                Olympiad = random.NextDouble() < 0.07 ? 1 : 0
            };

            record.Result = EstimateAdmissionClass(record, random);
            records.Add(record);
        }

        return records;
    }

    public static List<ApplicantRecord> LoadCsv(string content)
    {
        var lines = content.Split(["\r\n", "\n", "\r"], StringSplitOptions.None);
        if (lines.Length == 0) return [];

        var headers = ParseCsvLine(lines[0].TrimStart('\uFEFF'));
        var missing = AdmissionConstants.CsvColumns.Where(column => !headers.Contains(column)).ToArray();
        if (missing.Length > 0)
        {
            throw new InvalidOperationException("В CSV отсутствуют столбцы: " + string.Join(", ", missing));
        }

        var index = headers.Select((name, i) => (name, i)).ToDictionary(pair => pair.name, pair => pair.i);
        var records = new List<ApplicantRecord>();
        for (var lineIndex = 1; lineIndex < lines.Length; lineIndex++)
        {
            if (string.IsNullOrWhiteSpace(lines[lineIndex])) continue;

            var values = ParseCsvLine(lines[lineIndex]);
            string Value(string name) => index.ContainsKey(name) && index[name] < values.Count ? values[index[name]] : string.Empty;

            var record = new ApplicantRecord
            {
                AvgCertificate = ParseDouble(Value("avg_certificate")),
                MathGrade = (int)ParseDouble(Value("math_grade")),
                RussianGrade = (int)ParseDouble(Value("russian_grade")),
                ProfileGrade = (int)ParseDouble(Value("profile_grade")),
                Specialty = Value("specialty"),
                EducationForm = Value("education_form"),
                Places = (int)ParseDouble(Value("places")),
                Competition = ParseDouble(Value("competition")),
                PreviousPassScore = ParseDouble(Value("previous_pass_score")),
                Benefit = (int)ParseDouble(Value("benefit")),
                Olympiad = (int)ParseDouble(Value("olympiad")),
                Result = AdmissionConstants.ResultToIndex(Value("result"))
            };

            ValidateRecord(record);
            records.Add(record);
        }

        return records;
    }

    public static string SaveCsv(IReadOnlyList<ApplicantRecord> records)
    {
        var builder = new StringBuilder();
        builder.AppendLine(string.Join(",", AdmissionConstants.CsvColumns));
        foreach (var record in records)
        {
            var values = new[]
            {
                FormatDouble(record.AvgCertificate),
                record.MathGrade.ToString(CultureInfo.InvariantCulture),
                record.RussianGrade.ToString(CultureInfo.InvariantCulture),
                record.ProfileGrade.ToString(CultureInfo.InvariantCulture),
                EscapeCsv(record.Specialty),
                EscapeCsv(record.EducationForm),
                record.Places.ToString(CultureInfo.InvariantCulture),
                FormatDouble(record.Competition),
                FormatDouble(record.PreviousPassScore),
                record.Benefit.ToString(CultureInfo.InvariantCulture),
                record.Olympiad.ToString(CultureInfo.InvariantCulture),
                EscapeCsv(AdmissionConstants.IndexToResult(record.Result))
            };
            builder.AppendLine(string.Join(",", values));
        }

        return builder.ToString();
    }

    private static int EstimateAdmissionClass(ApplicantRecord record, Random random)
    {
        var parameters = AdmissionConstants.SpecialtyParams[record.Specialty];
        var formBonus = record.EducationForm == "Платно" ? 0.34 : 0.0;
        formBonus += record.EducationForm == "Заочная бюджет" ? 0.12 : 0.0;
        var score =
            record.AvgCertificate * 0.47
            + record.MathGrade * 0.10
            + record.RussianGrade * 0.08
            + record.ProfileGrade * 0.14
            + record.Benefit * 0.24
            + record.Olympiad * 0.18
            + formBonus
            + record.Places / 120.0 * 0.12
            - record.PreviousPassScore * 0.33
            - record.Competition * 0.09
            - parameters.Difficulty
            + (random.NextDouble() * 0.32 - 0.16);

        if (score < 1.35) return 0;
        return score < 1.80 ? 1 : 2;
    }

    private static string ChooseForm(string[] forms, Random random)
    {
        var firstWeight = forms[0] == "Заочная бюджет" ? 0.80 : 0.86;
        return random.NextDouble() < firstWeight ? forms[0] : forms[^1];
    }

    private static double Normalize(double value, string name)
    {
        var (low, high) = AdmissionConstants.NumericRanges[name];
        return (value - low) / (high - low);
    }

    private static void CheckRange(string name, double value)
    {
        var (low, high) = AdmissionConstants.NumericRanges[name];
        if (value < low || value > high)
            throw new InvalidOperationException($"Поле {name} должно быть в диапазоне {low}..{high}");
    }

    private static double Clamp(double value, double low, double high) => Math.Max(low, Math.Min(high, value));

    private static double NextGaussian(Random random, double mean, double deviation)
    {
        var u1 = 1.0 - random.NextDouble();
        var u2 = 1.0 - random.NextDouble();
        var standard = Math.Sqrt(-2.0 * Math.Log(u1)) * Math.Cos(2.0 * Math.PI * u2);
        return mean + deviation * standard;
    }

    private static double ParseDouble(string value) => double.Parse(value.Replace(',', '.'), NumberStyles.Float, CultureInfo.InvariantCulture);
    private static string FormatDouble(double value) => value.ToString("0.##", CultureInfo.InvariantCulture);

    private static string EscapeCsv(string value)
    {
        if (!value.Contains(',') && !value.Contains('"') && !value.Contains('\n') && !value.Contains('\r'))
            return value;

        return "\"" + value.Replace("\"", "\"\"") + "\"";
    }

    private static List<string> ParseCsvLine(string line)
    {
        var result = new List<string>();
        var builder = new StringBuilder();
        var inQuotes = false;

        for (var i = 0; i < line.Length; i++)
        {
            var current = line[i];
            if (current == '"')
            {
                if (inQuotes && i + 1 < line.Length && line[i + 1] == '"')
                {
                    builder.Append('"');
                    i++;
                }
                else
                {
                    inQuotes = !inQuotes;
                }
            }
            else if (current == ',' && !inQuotes)
            {
                result.Add(builder.ToString());
                builder.Clear();
            }
            else
            {
                builder.Append(current);
            }
        }

        result.Add(builder.ToString());
        return result;
    }
}
