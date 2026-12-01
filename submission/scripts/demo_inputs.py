"""Fabricated UI examples, never taken from an individual workbook row."""
EXAMPLES = {
    'legitimate': dict(ClaimAmount=1250., ClaimDate='2024-03-15', PatientAge=45,
        PatientIncome=65000., PatientGender='F', ProviderSpecialty='Cardiology',
        PatientMaritalStatus='Married', PatientEmploymentStatus='Employed',
        ClaimType='Routine', ClaimSubmissionMethod='Online', Cluster=0),
    'fraud': dict(ClaimAmount=9500., ClaimDate='2024-04-12', PatientAge=32,
        PatientIncome=25000., PatientGender='M', ProviderSpecialty='General Practice',
        PatientMaritalStatus='Single', PatientEmploymentStatus='Employed',
        ClaimType='Routine', ClaimSubmissionMethod='Paper', Cluster=1),
}
