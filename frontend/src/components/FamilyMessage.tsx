export function FamilyMessage({ recipient, text }: { recipient: string; text: string }) {
  return (
    <aside className="family-message">
      <b>Tin soạn sẵn cho {recipient}</b>
      <p>{text}</p>
      <small>Chỉ hiện ở đây, chưa gửi cho ai.</small>
    </aside>
  );
}
