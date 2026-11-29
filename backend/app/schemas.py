from pydantic import BaseModel, Field
from typing import Optional, List, Any, Literal
from datetime import datetime


class TaskCreate(BaseModel):
    id: Optional[str] = None
    num: Optional[int] = None
    title: str
    bucket: str = "Karya"
    weightage: Optional[str] = None
    time_horizon: Optional[str] = None
    life_area: Optional[str] = None
    ch: Optional[int] = None
    multitask: Optional[bool] = None
    origin_bucket: Optional[str] = "Karya"
    state_history: Optional[List[Any]] = []
    completed: Optional[bool] = False
    completed_timestamp: Optional[datetime] = None
    entry_timestamp: Optional[datetime] = None
    aging_days: Optional[int] = 0
    short_title: Optional[str] = None
    category: Optional[str] = None
    linked_tasks: Optional[List[Any]] = []
    depends_on: Optional[str] = None
    due_date: Optional[str] = None
    due_time: Optional[str] = None
    duration_min: Optional[int] = None
    deadline_set_at: Optional[str] = None
    no_date_given: Optional[bool] = None
    due_date_at: Optional[str] = None
    needs_area: Optional[bool] = None
    details: Optional[str] = None
    contacts: Optional[List[Any]] = None
    follow_up_text: Optional[str] = None
    follow_up_gap: Optional[int] = None
    follows_id: Optional[str] = None
    follow_up_spawned_id: Optional[str] = None
    cc: Optional[str] = None
    links: Optional[List[Any]] = None
    wa_msg: Optional[str] = None
    snooze_until: Optional[int] = None
    ignore_until: Optional[int] = None
    schedule: Optional[Any] = None
    bucket_reason: Optional[str] = None
    bucket_by: Optional[str] = None
    bucket_at: Optional[int] = None
    date_reason: Optional[str] = None
    source_url: Optional[str] = None
    task_code: Optional[str] = None
    contact_name: Optional[str] = None
    contact_card: Optional[Any] = None
    contact_card_for: Optional[str] = None
    contact_state: Optional[str] = None
    pin: Optional[Any] = None
    pin_ask: Optional[str] = None
    contact_auto: Optional[bool] = None
    contact_manual: Optional[bool] = None
    contact_tried: Optional[bool] = None


class TaskUpdate(BaseModel):
    num: Optional[int] = None
    title: Optional[str] = None
    bucket: Optional[str] = None
    weightage: Optional[str] = None
    time_horizon: Optional[str] = None
    life_area: Optional[str] = None
    ch: Optional[int] = None
    multitask: Optional[bool] = None
    completed: Optional[bool] = None
    completed_timestamp: Optional[datetime] = None
    state_history: Optional[List[Any]] = None
    transition_count: Optional[int] = None
    aging_days: Optional[int] = None
    origin_bucket: Optional[str] = None
    short_title: Optional[str] = None
    category: Optional[str] = None
    linked_tasks: Optional[List[Any]] = None
    depends_on: Optional[str] = None
    due_date: Optional[str] = None
    due_time: Optional[str] = None
    duration_min: Optional[int] = None
    deadline_set_at: Optional[str] = None
    no_date_given: Optional[bool] = None
    due_date_at: Optional[str] = None
    needs_area: Optional[bool] = None
    details: Optional[str] = None
    contacts: Optional[List[Any]] = None
    follow_up_text: Optional[str] = None
    follow_up_gap: Optional[int] = None
    follows_id: Optional[str] = None
    follow_up_spawned_id: Optional[str] = None
    cc: Optional[str] = None
    links: Optional[List[Any]] = None
    wa_msg: Optional[str] = None
    snooze_until: Optional[int] = None
    ignore_until: Optional[int] = None
    schedule: Optional[Any] = None
    bucket_reason: Optional[str] = None
    bucket_by: Optional[str] = None
    bucket_at: Optional[int] = None
    date_reason: Optional[str] = None
    source_url: Optional[str] = None
    task_code: Optional[str] = None
    contact_name: Optional[str] = None
    contact_card: Optional[Any] = None
    contact_card_for: Optional[str] = None
    contact_state: Optional[str] = None
    pin: Optional[Any] = None
    pin_ask: Optional[str] = None
    contact_auto: Optional[bool] = None
    contact_manual: Optional[bool] = None
    contact_tried: Optional[bool] = None


class TaskOut(BaseModel):
    id: str
    user_id: str
    num: Optional[int]
    title: str
    bucket: str
    weightage: Optional[str]
    time_horizon: Optional[str]
    life_area: Optional[str]
    ch: Optional[int]
    multitask: Optional[bool]
    state_history: List[Any]
    transition_count: int
    origin_bucket: str
    completed: bool
    completed_timestamp: Optional[datetime]
    entry_timestamp: datetime
    aging_days: int
    short_title: Optional[str] = None
    category: Optional[str] = None
    linked_tasks: Optional[List[Any]] = None
    depends_on: Optional[str] = None
    due_date: Optional[str] = None
    due_time: Optional[str] = None
    duration_min: Optional[int] = None
    deadline_set_at: Optional[str] = None
    no_date_given: Optional[bool] = None
    due_date_at: Optional[str] = None
    needs_area: Optional[bool] = None
    details: Optional[str] = None
    contacts: Optional[List[Any]] = None
    follow_up_text: Optional[str] = None
    follow_up_gap: Optional[int] = None
    follows_id: Optional[str] = None
    follow_up_spawned_id: Optional[str] = None
    cc: Optional[str] = None
    links: Optional[List[Any]] = None
    wa_msg: Optional[str] = None
    snooze_until: Optional[int] = None
    ignore_until: Optional[int] = None
    schedule: Optional[Any] = None
    bucket_reason: Optional[str] = None
    bucket_by: Optional[str] = None
    bucket_at: Optional[int] = None
    date_reason: Optional[str] = None
    source_url: Optional[str] = None
    task_code: Optional[str] = None
    contact_name: Optional[str] = None
    contact_card: Optional[Any] = None
    contact_card_for: Optional[str] = None
    contact_state: Optional[str] = None
    pin: Optional[Any] = None
    pin_ask: Optional[str] = None
    contact_auto: Optional[bool] = None
    contact_manual: Optional[bool] = None
    contact_tried: Optional[bool] = None

    class Config:
        from_attributes = True


class LoginRequest(BaseModel):
    user_id: str
    password: str


class LoginResponse(BaseModel):
    access_token: str
    user_id: str
    display_name: str


class LLMImage(BaseModel):
    media_type: Literal["image/jpeg", "image/png", "image/gif", "image/webp"]
    data: str = Field(max_length=7_000_000)   # base64; Claude's limit is 5 MB per image


class LLMRequest(BaseModel):
    prompt: str
    # V29 Location AI asks for 2200 and V27's confirmation box / photo reading for 2600.
    max_tokens: int = Field(default=700, ge=1, le=4000)
    image: Optional[LLMImage] = None


class LLMResponse(BaseModel):
    text: str


class OCRRequest(BaseModel):
    image_base64: str


class OCRResponse(BaseModel):
    text: str


class BulkImportRequest(BaseModel):
    tasks: List[Any]


class BulkImportResponse(BaseModel):
    added: int
    updated: int
    completed_count: int
