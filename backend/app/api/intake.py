"""Nhập đơn thuốc: đọc ảnh, nhân viên y tế kiểm tra và sửa, có đồng ý mới tạo lịch gọi."""

from datetime import time
from typing import Annotated, Literal

from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel, Field, StringConstraints

from app.adapters.base import AdapterError, PrescriptionItem
from app.api.deps import Conn, Now, Services
from app.api.nurse import Staff
from app.db import insert, transaction
from app.radar.service import add_person
from app.schedule import plan, service
from app.schedule.service import iso

router = APIRouter(prefix="/api")
MAX_IMAGE_BYTES = 10 * 1024 * 1024
IMAGE_TYPES = {b"\x89PNG": "image/png", b"\xff\xd8\xff": "image/jpeg", b"RIFF": "image/webp"}
Text = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=80)]


class ItemIn(BaseModel):
    drug: Text
    dose: Text
    days: int


class PatientIn(BaseModel):
    staff: Staff
    name: Text
    pronoun: Literal["bà", "ông"]
    age: int = Field(ge=18, le=120)
    condition: Text
    call_time: time
    items: list[ItemIn] = Field(min_length=1, max_length=10)
    checked: bool
    consent: bool


@router.post("/prescriptions/read")
async def read_prescription(request: Request, services: Services):
    """Đọc ảnh đơn thuốc. Ảnh không được lưu lại."""
    data = bytearray()
    async for chunk in request.stream():
        data += chunk
        if len(data) > MAX_IMAGE_BYTES:
            raise HTTPException(413, "Ảnh quá lớn, tối đa 10 MB")
    mime = next((m for head, m in IMAGE_TYPES.items() if data.startswith(head)), None)
    if mime is None:
        raise HTTPException(415, "Chỉ nhận ảnh PNG, JPEG hoặc WebP")
    try:
        items: list[PrescriptionItem] = services.ocr.read_prescription(bytes(data), mime)
    except AdapterError as e:
        raise HTTPException(502, str(e)) from None
    return {"provider": services.ocr.name, "is_mock": services.ocr.name == "mock", "items": [i.model_dump() for i in items]}


@router.post("/patients", status_code=201)
def create_patient(body: PatientIn, conn: Conn, now: Now):
    if not body.checked:
        raise HTTPException(422, "Nhân viên y tế chưa xác nhận đã kiểm tra đơn")
    if not body.consent:
        raise HTTPException(422, "Người bệnh chưa đồng ý nhận cuộc gọi")
    if not plan.EARLIEST_HOUR <= body.call_time.hour < plan.LATEST_HOUR:
        raise HTTPException(422, f"Giờ gọi phải từ {plan.EARLIEST_HOUR} giờ đến trước {plan.LATEST_HOUR} giờ")
    if any(i.days != plan.REVISIT_DAY for i in body.items):
        raise HTTPException(422, "Lịch gọi hiện chỉ dùng cho đơn 90 ngày")
    with transaction(conn):
        patient_id = insert(
            conn, "patients", name=body.name, pronoun=body.pronoun, age=body.age, condition=body.condition,
            start_date=now.date().isoformat(), call_time=f"{body.call_time:%H:%M}",
        )
        for item in body.items:
            insert(conn, "prescriptions", patient_id=patient_id, drug=item.drug, dose=item.dose, days=item.days)
        service.create_schedule(conn, patient_id, now.date(), body.call_time)
        insert(conn, "consents", patient_id=patient_id, kind="nhan_cuoc_goi", granted=1, at=iso(now))
        insert(
            conn, "staff_actions", patient_id=patient_id, staff=body.staff, kind="nhap_don",
            detail="Đã kiểm tra đơn, người bệnh đồng ý nhận cuộc gọi", at=iso(now),
        )
        if len(body.items) == 1:  # Radar so từng người theo một thuốc, đơn nhiều thuốc thì chưa đưa vào.
            add_person(conn, patient_id, body.items[0].drug)
    return {"id": patient_id, "calls": len(plan.build_schedule(now.date(), body.call_time))}
