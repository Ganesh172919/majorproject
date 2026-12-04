/** Display labels only. Stored and model-facing enum values stay unchanged. */
const labels: Record<string, string> = {
  Orthopedics: 'Orthopaedics', Pediatrics: 'Paediatrics', 'General Practice': 'General medicine (GP)',
  Inpatient: 'Inpatient (IPD)', Outpatient: 'Outpatient (OPD)', Routine: 'Routine check-up',
  Online: 'Online (insurer or TPA portal)', Paper: 'Paper claim form', Phone: 'Phone (call centre)',
  ESCALATED_TO_SIU: 'Escalate to fraud investigation', ESCALATE_TO_SIU: 'Escalate to fraud investigation',
  MANUAL_REVIEW: 'Manual review', ROUTINE_REVIEW: 'Routine human review',
}
export function displayEnum(value: string) { return labels[value] ?? value }
