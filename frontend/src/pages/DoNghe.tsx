import { useCallback, useEffect, useRef, useState } from "react";
import { Failed, Skeleton } from "../components/States";
import { Verdict } from "../components/Verdict";
import { request } from "../lib/api";
import { dateTime } from "../lib/format";
import { createRecorder, type Recorder } from "../lib/recorder";

interface Wer {
  stt: string;
  on_server: boolean;
  measured_at: string | null;
  sentences: { text: string; read: { heard: string; errors: number } | null }[];
  word_errors: number;
  word_total: number;
  wer: number | null;
}
const TARGET = 0.15;

/** Người thật đọc 20 câu vào micro để đo chữ nghe sai. Chưa đọc đủ thì không ra số. */
export function DoNghe() {
  const [data, setData] = useState<Wer | null>(null);
  const [error, setError] = useState("");
  const [phase, setPhase] = useState<"cho" | "dang_doc" | "dang_nghe">("cho");
  const [again, setAgain] = useState<number | null>(null);
  const recorder = useRef<Recorder | null>(null);

  const load = useCallback(() => {
    setError("");
    request<Wer>("/wer").then(setData, (e: Error) => setError(e.message));
  }, []);
  useEffect(load, [load]);
  useEffect(() => () => recorder.current?.close(), []);

  if (error && !data) return <Failed message={error} onRetry={load} />;
  if (!data) return <Skeleton kind="row" rows={5} />;

  const next = data.sentences.findIndex((s) => !s.read);
  const index = again ?? next;
  const read = data.sentences.filter((s) => s.read).length;

  async function start() {
    setError("");
    recorder.current ??= createRecorder();
    try {
      await recorder.current.start();
      setPhase("dang_doc");
    } catch {
      setError("Chưa dùng được micro. Bấm biểu tượng bên trái địa chỉ trang, cho phép Micro, rồi bấm lại.");
    }
  }
  async function stop() {
    const wav = recorder.current?.stop();
    if (!wav) {
      setPhase("cho");
      return;
    }
    setPhase("dang_nghe");
    try {
      setData(await request<Wer>(`/wer/${index}`, { method: "POST", headers: { "Content-Type": "audio/wav" }, body: wav }));
      setAgain(null);
    } catch (e) {
      setError((e as Error).message);
    }
    setPhase("cho");
  }

  return (
    <>
      <p className="sheet-row">
        Đọc to 20 câu bằng giọng bình thường, như đang nói điện thoại. Máy đếm số từ nghe sai. Chỉ lưu chữ, không lưu tiếng.
      </p>
      {!data.on_server ? (
        <p className="sheet-row">
          <b>Chưa đo được vì bộ nghe ở máy chủ chưa bật.</b> Mở tệp <code>.env</code>, đặt <code>STT_PROVIDER=local</code>, rồi chạy lại hệ thống. Cách tải mô hình ở README.
        </p>
      ) : (
        index >= 0 && (
          <section className="sheet-row read-card" aria-live="polite">
            <p>
              Câu {index + 1}/{data.sentences.length}
            </p>
            <h2>{data.sentences[index].text}</h2>
            {phase === "dang_doc" ? (
              <button className="btn pri" onClick={() => void stop()}>
                Đọc xong
              </button>
            ) : (
              <button className="btn pri" disabled={phase === "dang_nghe"} onClick={() => void start()}>
                {phase === "dang_nghe" ? "Đang nghe lại..." : "Bắt đầu đọc"}
              </button>
            )}
          </section>
        )
      )}
      {error && (
        <p className="sheet-row" role="alert">
          <b>{error}</b>
        </p>
      )}
      <dl className="scores">
        <div>
          <dt>
            Chữ nghe sai (WER)
            <small>Mục tiêu tối đa 15%</small>
          </dt>
          <dd>{data.wer === null ? "Chưa đo" : `${(data.wer * 100).toLocaleString("vi-VN", { maximumFractionDigits: 1 })}%`}</dd>
          <dd>{data.wer === null ? <span>Đã đọc {read}/20</span> : <Verdict ok={data.wer <= TARGET} yes="Đạt" no="Chưa đạt" />}</dd>
        </div>
      </dl>
      {read > 0 && (
        <section className="sheet-row">
          <p>
            Bộ nghe {data.stt}, sai {data.word_errors} trên {data.word_total} từ{data.measured_at && `, đo lúc ${dateTime(data.measured_at)}`}.
          </p>
          <ol className="read-list">
            {data.sentences.map((s, i) =>
              s.read ? (
                <li key={i} value={i + 1}>
                  {s.text}
                  <br />
                  Máy nghe: <b>{s.read.heard || "không nghe được gì"}</b>, sai {s.read.errors} từ{" "}
                  <button disabled={phase !== "cho"} onClick={() => setAgain(i)}>
                    Đọc lại câu {i + 1}
                  </button>
                </li>
              ) : null,
            )}
          </ol>
          <button disabled={phase !== "cho"} onClick={() => void request<Wer>("/wer", { method: "DELETE" }).then((d) => (setAgain(null), setData(d)), (e: Error) => setError(e.message))}>
            Đo lại từ đầu
          </button>
        </section>
      )}
    </>
  );
}
