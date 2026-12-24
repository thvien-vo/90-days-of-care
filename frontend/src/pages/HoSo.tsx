import { useState } from "react";
import { Avatar } from "../components/Avatar";
import { Calendar } from "../components/Calendar";
import { CareActions } from "../components/Composer";
import { FamilyMessage } from "../components/FamilyMessage";
import { Icon } from "../components/Icon";
import { LevelBadge } from "../components/LevelBadge";
import { Link } from "../components/Link";
import { PageHead } from "../components/PageHead";
import { RedAlarm } from "../components/RedAlarm";
import { Empty, Skeleton } from "../components/States";
import { Tabs } from "../components/Tabs";
import { Talk } from "../components/Talk";
import { useCare } from "../lib/care";
import { capital, clock, dateTime, dayMonth, fullTime, LEVEL_TEXT, OUTCOME_TEXT } from "../lib/format";
import { nurseApi, type CallRecord, type PatientDetail } from "../lib/nurse";
import { later, toastError } from "../lib/toast";

/** Hồ sơ người bệnh, bố cục như trang cá nhân. */
export function HoSo({ id, tab = "" }: { id: number; tab?: string }) {
  const { details, queue, patients } = useCare();
  const detail = details?.get(id);
  const name = detail?.name ?? patients.find((p) => p.id === id)?.name;
  if (!name)
    return (
      <Empty title="Không có người bệnh này">
        <Link className="btn pri" to="/tim">
          Tìm người bệnh
        </Link>
      </Empty>
    );
  const item = queue.waiting.find((w) => w.patient_id === id);
  const level = item?.level ?? detail?.calls.find((c) => c.level)?.level ?? undefined;
  const base = `/nguoi-benh/${id}`;
  return (
    <>
      <PageHead title={capital(name)} back="/" />
      <RedAlarm />
      {!detail ? (
        <Skeleton kind="page" rows={2} />
      ) : (
        <div className="prof">
          <header>
            <Avatar id={id} name={name} size={132} ring={item ? "chua" : undefined} />
            <div className="prof-text">
              <div className="t">
                <h1>{capital(name)}</h1>
                <CareActions id={id} name={name} item={item} level={level}>
                  {!item && (
                    <Link className="btn pri" to={`/cuoc-goi/${id}`}>
                      <Icon name="phone" size={18} />
                      Mở cuộc gọi
                    </Link>
                  )}
                </CareActions>
              </div>
              <Counts schedule={detail.schedule} />
              <Bio detail={detail} />
              {item && (
                <p className="prof-level">
                  <LevelBadge level={item.level} /> {item.reasons.map((r) => r.text).join(". ")}
                </p>
              )}
            </div>
          </header>
          <Tabs
            label="Hồ sơ"
            current={tab ? `${base}/${tab}` : base}
            items={[
              { to: base, text: "Lịch 90 ngày" },
              { to: `${base}/cuoc-goi`, text: "Cuộc gọi" },
              { to: `${base}/dieu-ai-nho`, text: "Điều AI nhớ" },
              { to: `${base}/nhat-ky`, text: "Nhật ký" },
            ]}
          />
          {tab === "" && <Calendar schedule={detail.schedule} today={detail.today_day} />}
          {tab === "cuoc-goi" && <Calls detail={detail} />}
          {tab === "dieu-ai-nho" && <Memories detail={detail} />}
          {tab === "nhat-ky" && <Log detail={detail} />}
        </div>
      )}
    </>
  );
}

export function Counts({ schedule }: { schedule: { status: string }[] }) {
  const count = (status: string) => schedule.filter((s) => s.status === status).length;
  return (
    <ul className="counts">
      <li>
        <b>{count("hoan_thanh")}</b> cuộc đã gọi
      </li>
      <li>
        <b>{count("cho_goi")}</b> cuộc sắp tới
      </li>
      <li>
        <b>{count("lo")}</b> cuộc lỡ
      </li>
    </ul>
  );
}

function Bio({ detail }: { detail: PatientDetail }) {
  const first = detail.schedule[0];
  return (
    <p>
      <b>
        {detail.age} tuổi, {detail.condition.toLowerCase()}
      </b>
      <br />
      {detail.prescriptions.map((p) => `${p.drug}, ${p.dose}`).join("; ")}.{first && ` Gọi lúc ${clock(first.at)}.`} Hôm nay là ngày {detail.today_day}, tái khám {dayMonth(detail.revisit_date)}.
    </p>
  );
}

function Calls({ detail }: { detail: PatientDetail }) {
  if (!detail.calls.length)
    return (
      <Empty title="Chưa có cuộc gọi nào">
        <p>Cuộc đầu tiên xong thì lời thoại hiện ở đây.</p>
      </Empty>
    );
  return detail.calls.map((c, i) => <CallItem key={c.id} call={c} open={i === 0} name={detail.name} />);
}

function CallItem({ call, open, name }: { call: CallRecord; open: boolean; name: string }) {
  return (
    <details className="fold" open={open}>
      <summary>
        <b title={fullTime(call.started_at)}>{dateTime(call.started_at)}</b>
        <span>
          {call.started_by === "nguoi_benh" && "Người bệnh tự gọi. "}
          {call.reasons[0]?.text ?? (call.outcome ? OUTCOME_TEXT[call.outcome] : "Đang gọi")}
        </span>
        {call.level && <LevelBadge level={call.level} />}
      </summary>
      {call.recording_allowed === 0 && <p className="no-audio">Cuộc này không ghi âm.</p>}
      {call.reasons.some((r) => r.code === "chi_tu_khoa") && <p className="no-audio">Mô hình AI không trả lời trong cuộc này, máy chỉ xét bằng từ khóa.</p>}
      <Talk lines={call.turns} name={name} />
      {call.family_message && <FamilyMessage {...call.family_message} />}
    </details>
  );
}

const forgotten = new Set<number>(); // Đã bấm xóa, đang chờ gửi. Ẩn ngay để không nhìn thấy lại.

function Memories({ detail }: { detail: PatientDetail }) {
  const { staff, refresh } = useCare();
  const [, redraw] = useState(0);
  const memories = detail.memories.filter((m) => !forgotten.has(m.id));
  function forget(id: number) {
    const show = () => {
      forgotten.delete(id);
      redraw((n) => n + 1);
    };
    forgotten.add(id);
    redraw((n) => n + 1);
    later("Đã xóa một điều AI nhớ", () => void nurseApi.forget(id, staff).then(refresh).catch((e) => (show(), toastError(e))), show);
  }
  if (!memories.length)
    return (
      <Empty title="AI chưa nhớ chuyện nào">
        <p>Khi {detail.name} kể chuyện đời thường, AI ghi lại tối đa 5 chuyện gần nhất để lần sau hỏi thăm.</p>
      </Empty>
    );
  return (
    <ul className="lines">
      {memories.map((m) => (
        <li key={m.id}>
          <div>
            <b>{capital(m.text)}</b>
            <small>
              Từ cuộc gọi ngày {dayMonth(m.created_at)}
              {m.sentiment === "buon" && ". Chuyện buồn, AI không tự nhắc lại"}
            </small>
          </div>
          <button aria-label={`Xóa: ${m.text}`} onClick={() => forget(m.id)}>
            Xóa
          </button>
        </li>
      ))}
    </ul>
  );
}

function Log({ detail }: { detail: PatientDetail }) {
  if (!detail.actions.length)
    return (
      <Empty title="Chưa có gì trong nhật ký">
        <p>Mỗi lần gọi lại, ghi chú hoặc đổi mức đều được ghi ở đây, kèm tên người làm.</p>
      </Empty>
    );
  return (
    <ul className="lines">
      {detail.actions.map((a, i) => (
        <li key={i}>
          <div>
            <b>{actionText(a)}</b>
            {a.detail && <p>{a.detail}</p>}
            <small title={fullTime(a.at)}>
              {a.staff}, {dateTime(a.at)}
            </small>
          </div>
        </li>
      ))}
    </ul>
  );
}

function actionText(a: PatientDetail["actions"][number]): string {
  if (a.kind === "doi_muc" && a.level_from && a.level_to) return `Đổi mức ${LEVEL_TEXT[a.level_from]} sang ${LEVEL_TEXT[a.level_to]}`;
  return { da_goi: "Đã gọi lại", ghi_chu: "Ghi chú", xoa_tri_nho: "Xóa một điều AI nhớ", nhan_ca: "Đã nhận ca khẩn", nhap_don: "Nhập đơn thuốc" }[a.kind] ?? a.kind;
}
