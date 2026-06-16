namespace AdmissionPredictorCSharp.Models;

public sealed class ApplicantRecord
{
    public double AvgCertificate { get; set; }
    public int MathGrade { get; set; }
    public int RussianGrade { get; set; }
    public int ProfileGrade { get; set; }
    public string Specialty { get; set; } = string.Empty;
    public string EducationForm { get; set; } = string.Empty;
    public int Places { get; set; }
    public double Competition { get; set; }
    public double PreviousPassScore { get; set; }
    public int Benefit { get; set; }
    public int Olympiad { get; set; }
    public int Result { get; set; }

    public string BenefitText => Benefit == 1 ? "да" : "нет";
    public string OlympiadText => Olympiad == 1 ? "да" : "нет";
    public string ResultText => AdmissionConstants.IndexToResult(Result);

    public ApplicantRecord CloneWithoutResult()
    {
        return new ApplicantRecord
        {
            AvgCertificate = AvgCertificate,
            MathGrade = MathGrade,
            RussianGrade = RussianGrade,
            ProfileGrade = ProfileGrade,
            Specialty = Specialty,
            EducationForm = EducationForm,
            Places = Places,
            Competition = Competition,
            PreviousPassScore = PreviousPassScore,
            Benefit = Benefit,
            Olympiad = Olympiad
        };
    }
}
