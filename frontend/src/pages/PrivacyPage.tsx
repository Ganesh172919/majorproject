import { usePrivacyNotice } from '../lib/privacy'

export function PrivacyPage() {
  const notice = usePrivacyNotice()
  return <article className="card privacy-notice">
    <h1>Research demo privacy notice</h1>
    <p className="notice notice-info">Draft pending faculty review. Use synthetic information only. Do not enter real patient information.</p>
    <p>Version: {notice?.version ?? 'Loading…'} · Language: English (India).</p>
    <h2>Information and purposes</h2>
    <ul>
      <li>Account: name, username, email, role, a password hash and session records, used for sign-in and account ownership. Passwords are never included in data exports.</li>
      <li>Synthetic claim inputs, optional policy/hospital context and saved evaluation outputs, used for research demonstrations and your saved history. Single-model previews do not automatically save a claim.</li>
      <li>Signed-in chat messages and answers, used for your conversation history. Uploaded documents are processed locally; the research portal may retain a document fingerprint and comparison results.</li>
      <li>Security and request metadata, used to investigate access problems and protect the service. New security events contain no claim bodies or message text.</li>
    </ul>
    <h2>Optional cloud processing</h2>
    <p>Cloud use is off unless you grant optional consent. Without it, decisions and explanations use labelled local methods. With it, configured LLM providers may receive de-identified evidence summaries and may process them outside India. Names, identifiers, PIN and state are excluded from provider packets. Raw document images are blocked. De-identification does not establish anonymity or an independent security guarantee.</p>
    <h2>Storage and retention</h2>
    <p>The application stores active records on the operator's computer. The intended deployment is this PC in India; the operator must verify its physical location and access controls.</p>
    <p>Saved chats, evaluations, user-entered claims and inactive non-demo accounts expire after {notice?.retention_days ?? 365} days. Cleanup runs at startup and daily. Minimal security events are retained for {notice?.security_log_days ?? 365} days. Public synthetic benchmark rows are retained.</p>
    <p>Account erasure removes active owned records and sessions and returns a random receipt without your name or identifier. Local backups, historical files, unassigned legacy audit evidence and any provider-held records require the operator's documented retention and erasure process; this demo does not claim to erase those automatically.</p>
    <h2>Your choices and account controls</h2>
    <p>From Auth / History you can grant or withdraw optional cloud consent, download your data, correct your name/email, or erase your account after confirming your password. Exported stored records identify their original dataset units and the INR mapping factor. Withdrawing cloud consent takes effect for subsequent provider requests; it cannot recall an already-sent request.</p>
    <p>This service is for adult reviewers using synthetic examples. It does not accept real children's data or implement verifiable parental consent.</p>
    <h2>Grievance contact and notice review</h2>
    <p>{notice?.grievance_contact_email ? <a href={`mailto:${notice.grievance_contact_email}`}>{notice.grievance_contact_email}</a> : 'Grievance contact is not configured. The project owner must supply it and approve this notice before use beyond synthetic demonstrations.'}</p>
    <p>These controls are research engineering safeguards. They are not a declaration of DPDP compliance, clinical validation or permission to process real insurance claims.</p>
  </article>
}
