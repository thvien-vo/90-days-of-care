"""Schema của thông tin bóc từ lời kể. Không nghe được thì để null, không đoán."""

from enum import StrEnum

from pydantic import BaseModel, ConfigDict, Field


class Level(StrEnum):
    XANH = "xanh"
    VANG = "vang"
    NGHI_DO = "nghi_do"  # Mô hình nghi dấu hiệu khẩn, hỏi lại mà chưa rõ. Người trực phải gọi kiểm tra ngay.
    DO = "do"

    @property
    def rank(self) -> int:
        return {"xanh": 0, "vang": 1, "nghi_do": 2, "do": 3}[self.value]


class Reason(StrEnum):
    QUEN = "quen"
    HET_THUOC = "het_thuoc"
    THAY_KHOE = "thay_khoe"
    KHO_CHIU = "kho_chiu"
    KHAC = "khac"


class Mood(StrEnum):
    VUI = "vui"
    BINH_THUONG = "binh_thuong"
    BUON = "buon"
    TUYET_VONG = "tuyet_vong"


class RedFlag(StrEnum):
    DAU_NGUC = "dau_nguc"
    KHO_THO = "kho_tho"
    NGAT = "ngat"
    YEU_LIET = "yeu_liet"
    NOI_KHO = "noi_kho"
    TUYET_VONG = "tuyet_vong"


RED_FLAG_LABELS = {
    RedFlag.DAU_NGUC: "đau ngực",
    RedFlag.KHO_THO: "khó thở",
    RedFlag.NGAT: "ngất",
    RedFlag.YEU_LIET: "yếu liệt",
    RedFlag.NOI_KHO: "nói khó",
    RedFlag.TUYET_VONG: "tuyệt vọng",
}


class Strict(BaseModel):
    model_config = ConfigDict(extra="forbid")


class BoolItem(Strict):
    value: bool
    quote: str


class IntItem(Strict):
    value: int = Field(ge=0, le=90)
    quote: str


class TextItem(Strict):
    value: str = Field(min_length=1)
    quote: str


class ReasonItem(Strict):
    value: Reason
    quote: str


class MoodItem(Strict):
    value: Mood
    quote: str


class SymptomItem(Strict):
    name: str = Field(min_length=1)
    quote: str


class RedFlagItem(Strict):
    code: RedFlag
    quote: str


class TurnExtraction(Strict):
    """Kết quả bóc từ một lượt nói. Mô hình ngôn ngữ phải trả đúng schema này."""

    missed_dose: BoolItem | None = None
    missed_days: IntItem | None = None
    reason: ReasonItem | None = None
    symptoms: list[SymptomItem] = []
    onset: TextItem | None = None
    after_medication: BoolItem | None = None
    red_flags: list[RedFlagItem] = []
    mood: MoodItem | None = None
    confidence: float = Field(ge=0, le=1)


class CallSymptom(SymptomItem):
    turn_no: int


class CallRedFlag(RedFlagItem):
    turn_no: int
    source: str  # luat | hoi_lai (mô hình nghi, người bệnh xác nhận)


class CallExtraction(Strict):
    """Thông tin gộp của cả cuộc gọi. turn_no trỏ về lượt nói làm bằng chứng."""

    missed_dose: BoolItem | None = None
    missed_days: IntItem | None = None
    reason: ReasonItem | None = None
    symptoms: list[CallSymptom] = []
    onset: TextItem | None = None
    after_medication: BoolItem | None = None
    red_flags: list[CallRedFlag] = []
    mood: MoodItem | None = None
    confidence: float = 1.0
    evidence_turns: dict[str, int] = {}
