using System.Text;
using System.Text.Json;
using AdmissionPredictorCSharp.Services;

namespace AdmissionPredictorCSharp.Models;

public sealed record TrainingRow(int Epoch, double Loss, double TrainAccuracy, double TestAccuracy);
public sealed record TrainingResult(IReadOnlyList<TrainingRow> History, IReadOnlyList<ApplicantRecord> TestRecords);
public sealed record PredictionResult(int ClassIndex, double[] Probabilities);

public sealed class AdmissionNeuralNetwork
{
    public int InputSize { get; set; }
    public int HiddenSize { get; set; }
    public int OutputSize { get; set; }
    public double[][] W1 { get; set; } = default!;
    public double[] B1 { get; set; } = default!;
    public double[][] W2 { get; set; } = default!;
    public double[] B2 { get; set; } = default!;

    public AdmissionNeuralNetwork(int inputSize, int hiddenSize = 16, int outputSize = 3, int seed = 11)
    {
        var random = new Random(seed);
        InputSize = inputSize;
        HiddenSize = hiddenSize;
        OutputSize = outputSize;
        W1 = CreateMatrix(hiddenSize, inputSize, random);
        B1 = new double[hiddenSize];
        W2 = CreateMatrix(outputSize, hiddenSize, random);
        B2 = new double[outputSize];
    }

    public AdmissionNeuralNetwork() { }

    public PredictionResult Predict(ApplicantRecord record)
    {
        var probabilities = Forward(AdmissionDataService.EncodeRecord(record)).Probabilities;
        var index = Array.IndexOf(probabilities, probabilities.Max());
        return new PredictionResult(index, probabilities);
    }

    public TrainingResult Train(IReadOnlyList<ApplicantRecord> records, int epochs = 700, double learningRate = 0.08, int seed = 3)
    {
        var (trainRecords, testRecords) = SplitDataset(records, seed: seed);
        var inputs = trainRecords.Select(AdmissionDataService.EncodeRecord).ToArray();
        var targets = trainRecords.Select(record =>
        {
            var target = new double[OutputSize];
            target[AdmissionConstants.ResultToIndex(record.Result)] = 1.0;
            return target;
        }).ToArray();
        
        var random = new Random(seed);
        var history = new List<TrainingRow>();

        for (var epoch = 1; epoch <= epochs; epoch++)
        {
            var order = Enumerable.Range(0, inputs.Length).ToArray();
            Shuffle(order, random);
            var loss = 0.0;

            foreach (var rowIndex in order)
            {
                var x = inputs[rowIndex];
                var y = targets[rowIndex];
                var forward = Forward(x);
                var hidden = forward.Hidden;
                var probabilities = forward.Probabilities;

                for (var k = 0; k < OutputSize; k++)
                    loss -= y[k] * Math.Log(probabilities[k] + 1e-12);

                var deltaOut = new double[OutputSize];
                for (var k = 0; k < OutputSize; k++)
                    deltaOut[k] = probabilities[k] - y[k];

                var deltaHidden = new double[HiddenSize];
                for (var j = 0; j < HiddenSize; j++)
                {
                    var error = 0.0;
                    for (var k = 0; k < OutputSize; k++)
                        error += deltaOut[k] * W2[k][j];
                    deltaHidden[j] = error * hidden[j] * (1.0 - hidden[j]);
                }

                for (var k = 0; k < OutputSize; k++)
                {
                    for (var j = 0; j < HiddenSize; j++)
                        W2[k][j] -= learningRate * deltaOut[k] * hidden[j];
                    B2[k] -= learningRate * deltaOut[k];
                }

                for (var j = 0; j < HiddenSize; j++)
                {
                    for (var i = 0; i < InputSize; i++)
                        W1[j][i] -= learningRate * deltaHidden[j] * x[i];
                    B1[j] -= learningRate * deltaHidden[j];
                }
            }

            if (epoch == 1 || epoch % 50 == 0 || epoch == epochs)
            {
                history.Add(new TrainingRow(epoch, loss / inputs.Length, Score(trainRecords), Score(testRecords)));
            }
        }
        return new TrainingResult(history, testRecords);
    }

    public double Score(IReadOnlyList<ApplicantRecord> records)
    {
        if (records.Count == 0) return 0.0;
        var correct = records.Count(record => Predict(record).ClassIndex == AdmissionConstants.ResultToIndex(record.Result));
        return (double)correct / records.Count;
    }

    public async Task SaveAsync(Stream stream)
    {
        var options = new JsonSerializerOptions { WriteIndented = true };
        await JsonSerializer.SerializeAsync(stream, this, options);
    }

    public static async Task<AdmissionNeuralNetwork> LoadAsync(Stream stream)
    {
        return await JsonSerializer.DeserializeAsync<AdmissionNeuralNetwork>(stream)
            ?? throw new InvalidOperationException("Не удалось загрузить модель.");
    }

    private (double[] Hidden, double[] Probabilities) Forward(double[] inputs)
    {
        var hidden = new double[HiddenSize];
        for (var j = 0; j < HiddenSize; j++)
        {
            var value = B1[j];
            for (var i = 0; i < InputSize; i++)
                value += W1[j][i] * inputs[i];
            hidden[j] = Sigmoid(value);
        }

        var outputRaw = new double[OutputSize];
        for (var k = 0; k < OutputSize; k++)
        {
            var value = B2[k];
            for (var j = 0; j < HiddenSize; j++)
                value += W2[k][j] * hidden[j];
            outputRaw[k] = value;
        }
        return (hidden, Softmax(outputRaw));
    }
    
    private static double[][] CreateMatrix(int rows, int columns, Random random)
    {
        var matrix = new double[rows][];
        for (var row = 0; row < rows; row++)
        {
            matrix[row] = new double[columns];
            for (var column = 0; column < columns; column++)
                matrix[row][column] = random.NextDouble() * 0.7 - 0.35;
        }
        return matrix;
    }

    private static (List<ApplicantRecord> TrainRecords, List<ApplicantRecord> TestRecords) SplitDataset(
        IReadOnlyList<ApplicantRecord> records, double testShare = 0.2, int seed = 7)
    {
        var shuffled = records.ToList();
        Shuffle(shuffled, new Random(seed));
        var testCount = Math.Max(1, (int)(shuffled.Count * testShare));
        return (shuffled.Skip(testCount).ToList(), shuffled.Take(testCount).ToList());
    }

    private static void Shuffle<T>(IList<T> values, Random random)
    {
        for (var i = values.Count - 1; i > 0; i--)
        {
            var j = random.Next(i + 1);
            (values[i], values[j]) = (values[j], values[i]);
        }
    }

    private static double Sigmoid(double value)
    {
        if (value < -60) return 0.0;
        if (value > 60) return 1.0;
        return 1.0 / (1.0 + Math.Exp(-value));
    }

    private static double[] Softmax(double[] values)
    {
        var max = values.Max();
        var exps = values.Select(value => Math.Exp(value - max)).ToArray();
        var total = exps.Sum();
        return exps.Select(value => value / total).ToArray();
    }
}
