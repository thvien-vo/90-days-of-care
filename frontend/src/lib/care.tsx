import { createContext, useCallback, useContext, useEffect, useMemo, useRef, useState, type ReactNode } from "react";
import { request, type Info, type PatientSummary } from "./api";
import { nurseApi, type PatientDetail, type Queue, type Waiting } from "./nurse";
import type { RadarData } from "./radar";
import { later, toastError } from "./toast";

const REFRESH_MS = 2000;
const STAFF_KEY = "nguoi-truc";

interface Care {
  info: Info;
  queue: Queue;
  patients: PatientSummary[];
  /** null khi đang tải lần đầu. */
  details: Map<number, PatientDetail> | null;
  radar: RadarData | null;
  staffList: string[];
  staff: string;
  setStaff: (staff: string) => void;
  /** Tải lại ngay sau khi vừa ghi gì đó. */
  refresh: () => Promise<void>;
  /** Ghi đã gọi. Người bệnh rời danh sách ngay, vài giây sau mới gửi lên máy chủ để còn hoàn tác. */
  markCalled: (item: Waiting, note: string) => void;
}
interface Snapshot {
  info: Info;
  queue: Queue;
  patients: PatientSummary[];
}
interface Called {
  item: Waiting;
  by: string;
  at: string;
}

const Context = createContext<Care | null>(null);
export const useCare = () => useContext(Context)!;

/** Dữ liệu chung của mọi trang, tự cập nhật mỗi 2 giây. */
export function CareProvider({ children }: { children: (state: { ready: boolean; error: string; retry: () => void }) => ReactNode }) {
  const [snapshot, setSnapshot] = useState<Snapshot | null>(null);
  const [details, setDetails] = useState<Care["details"]>(null);
  const [radar, setRadar] = useState<RadarData | null>(null);
  const [staffList, setStaffList] = useState<string[]>([]);
  const [staff, chooseStaff] = useState("");
  const [error, setError] = useState("");
  const [called, setCalled] = useState<Called[]>([]);
  const fixed = useRef<{ info: Info; staffList: string[] } | null>(null);
  const signature = useRef("");

  const load = useCallback(async (force: boolean) => {
    try {
      if (!fixed.current) {
        const [info, list] = await Promise.all([request<Info>("/info"), nurseApi.staff()]);
        fixed.current = { info, staffList: list };
        setStaffList(list);
        chooseStaff(list.find((s) => s === localStorage.getItem(STAFF_KEY)) ?? list[0]);
      }
      const [queue, patients] = await Promise.all([nurseApi.queue(), request<PatientSummary[]>("/patients")]);
      setSnapshot({ info: fixed.current.info, queue, patients });
      // Hồ sơ và tín hiệu thuốc nặng hơn, nên chỉ tải lại khi danh sách có gì đổi.
      const next = JSON.stringify([{ ...queue, now: "" }, patients]);
      if (force || next !== signature.current) {
        const [all, radarData] = await Promise.all([Promise.all(patients.map((p) => nurseApi.patient(p.id))), request<RadarData>("/radar")]);
        setDetails(new Map(all.map((d) => [d.id, d])));
        setRadar(radarData);
        signature.current = next;
      }
      setError("");
    } catch (e) {
      setError((e as Error).message);
    }
  }, []);
  const refresh = useCallback(() => load(true), [load]);

  useEffect(() => {
    let timer = 0;
    let stopped = false;
    const loop = async () => {
      await load(false);
      if (!stopped) timer = window.setTimeout(loop, REFRESH_MS);
    };
    void loop();
    return () => {
      stopped = true;
      clearTimeout(timer);
    };
  }, [load]);

  const value = useMemo<Care | null>(() => {
    if (!snapshot) return null;
    const { info, patients } = snapshot;
    return {
      info,
      patients,
      queue: withoutCalled(snapshot.queue, called),
      details,
      radar,
      staffList,
      staff,
      setStaff(next) {
        localStorage.setItem(STAFF_KEY, next);
        chooseStaff(next);
      },
      refresh,
      markCalled(item, note) {
        const mine: Called = { item, by: staff, at: snapshot.queue.now };
        const forget = () => setCalled((all) => all.filter((c) => c !== mine));
        setCalled((all) => [mine, ...all]);
        later(
          `Đã ghi nhận cuộc gọi cho ${item.name}`,
          () => void nurseApi.called(item.patient_id, mine.by, item.alert_ids, note).catch(toastError).then(refresh).then(forget),
          forget,
        );
      },
    };
  }, [snapshot, called, details, radar, staffList, staff, refresh]);

  return <Context value={value}>{children({ ready: value !== null, error, retry: () => void refresh() })}</Context>;
}

/** Cảnh báo mới tới sau khi bấm Đã gọi vẫn phải hiện, nên so theo mã cảnh báo chứ không theo người. */
function withoutCalled(queue: Queue, called: Called[]): Queue {
  const hidden = called.filter((c) => {
    const open = queue.waiting.find((w) => w.patient_id === c.item.patient_id);
    return open?.alert_ids.every((id) => c.item.alert_ids.includes(id));
  });
  if (!hidden.length) return queue;
  const ids = new Set(hidden.map((c) => c.item.patient_id));
  const justNow = hidden.map(({ item, at, by }) => ({ patient_id: item.patient_id, name: item.name, age: item.age, condition: item.condition, level: item.level, at, by }));
  return { ...queue, waiting: queue.waiting.filter((w) => !ids.has(w.patient_id)), handled: [...justNow, ...queue.handled] };
}
