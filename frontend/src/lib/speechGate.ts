/** Đoán lúc nào người bệnh bắt đầu nói và nói xong, chỉ dựa vào độ to. */

export type GateEvent = "bat_dau" | "tam_ngung" | "xong" | "khong_noi";

const MIN_LEVEL = 0.01;
const START_MS = 120; // Tiếng động ngắn hơn mức này không tính là nói.
export const PAUSE_MS = 500; // Ngừng chừng này thì chuyển chữ trước, cho đỡ phải chờ.
export const END_MS = 1300; // Người lớn tuổi hay ngắt giữa câu, nên chờ thêm rồi mới coi là nói xong.
const WAIT_MS = 8000;
const MAX_MS = 60000;

export class SpeechGate {
  private floor = 0.003;
  private loud = 0;
  private quiet = 0;
  private total = 0;
  private speaking = false;
  private paused = false;

  feed(level: number, ms: number): GateEvent | null {
    this.total += ms;
    const loud = level > Math.max(MIN_LEVEL, this.floor * 3);
    if (!loud) this.floor += (level - this.floor) * Math.min(1, ms / 500); // Quạt, xe cộ: tiếng nền từng nhà khác nhau.
    this.loud = loud ? this.loud + ms : Math.max(0, this.loud - ms);
    if (!this.speaking) {
      if (this.loud >= START_MS) {
        this.speaking = true;
        return "bat_dau";
      }
      return this.total >= WAIT_MS ? "khong_noi" : null;
    }
    if (this.total >= MAX_MS) return "xong";
    if (loud) {
      this.quiet = 0;
      this.paused = false;
      return null;
    }
    this.quiet += ms;
    if (this.quiet >= END_MS) return "xong";
    if (this.quiet >= PAUSE_MS && !this.paused) {
      this.paused = true;
      return "tam_ngung";
    }
    return null;
  }
}
