import type { ReactNode } from "react";
import type { PatientSummary } from "../lib/api";
import { useCare } from "../lib/care";
import { capital } from "../lib/format";
import { Avatar } from "./Avatar";
import { Icon } from "./Icon";
import { Link } from "./Link";

export function ChatHead({ patient, children }: { patient: PatientSummary; children?: ReactNode }) {
  const { details } = useCare();
  const day = details?.get(patient.id)?.today_day;
  const profile = `/nguoi-benh/${patient.id}`;
  return (
    <header className="chat-head">
      <Link to="/cuoc-goi" className="ico only-phone" aria-label="Về danh sách cuộc gọi">
        <Icon name="back" />
      </Link>
      <Link to={profile} tabIndex={-1} aria-hidden="true">
        <Avatar id={patient.id} name={patient.name} size={44} />
      </Link>
      <div>
        <Link to={profile} className="post-name">
          {capital(patient.name)}
        </Link>
        <small>
          {patient.age} tuổi, {patient.condition.toLowerCase()}.{day && ` Ngày ${day} trên 90`}
        </small>
      </div>
      {children}
    </header>
  );
}
