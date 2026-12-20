from sqlalchemy import Column, String, Boolean, DateTime, JSON, Integer, BigInteger, Text, func
from .database import Base


class Task(Base):
    __tablename__ = "tasks"

    id = Column(String, primary_key=True)
    user_id = Column(String, nullable=False, index=True)
    num = Column(Integer, nullable=True)
    title = Column(Text, nullable=False)
    bucket = Column(String(50), default="Karya")
    weightage = Column(String(10), nullable=True)
    time_horizon = Column(String(50), nullable=True)
    life_area = Column(String(100), nullable=True)
    ch = Column(Integer, nullable=True)
    multitask = Column(Boolean, nullable=True)
    state_history = Column(JSON, default=list)
    transition_count = Column(Integer, default=0)
    origin_bucket = Column(String(50), default="Karya")
    completed = Column(Boolean, default=False)
    completed_timestamp = Column(DateTime(timezone=True), nullable=True)
    entry_timestamp = Column(DateTime(timezone=True), server_default=func.now())
    aging_days = Column(Integer, default=0)
    # V9 fields. Columns must exist in Postgres first (ALTER TABLE ... ADD COLUMN).
    short_title = Column(Text, nullable=True)
    category = Column(String(100), nullable=True)
    linked_tasks = Column(JSON, nullable=True)
    depends_on = Column(String, nullable=True)
    # V14 Set Deadline picker. Columns must exist in Postgres first (add_v14_columns.py).
    due_date = Column(String(10), nullable=True)    # YYYY-MM-DD
    due_time = Column(String(5), nullable=True)     # HH:MM, optional
    duration_min = Column(Integer, nullable=True)   # task length in minutes
    # V15: when the date was last changed (ISO string). Restarts the overdue/Tamas clock.
    deadline_set_at = Column(String(40), nullable=True)
    # V17: task arrived with no date and was defaulted to Saturday 11:59 PM.
    no_date_given = Column(Boolean, nullable=True)
    # V18: when the exact due date was set (ISO string); wins over the Deadline word if newer than deadline_set_at.
    due_date_at = Column(String(40), nullable=True)
    # V18: AI could not tell Picturizze / ITC / Personal - the card asks DK to pick.
    needs_area = Column(Boolean, nullable=True)
    # V20: what Claude read from a photo (details text) and the people in it (contact list).
    details = Column(Text, nullable=True)
    contacts = Column(JSON, nullable=True)
    # V21 follow-ups: the next step held on a task, its gap in days, the task a follow-up came from,
    # and the follow-up a task already created (or "route2") so completing it again never duplicates.
    follow_up_text = Column(Text, nullable=True)
    follow_up_gap = Column(Integer, nullable=True)
    follows_id = Column(String, nullable=True)
    follow_up_spawned_id = Column(String, nullable=True)
    cc = Column(String(8), nullable=True)
    # V36: labelled links on a task, its one WhatsApp message, deck snooze / ignore times
    # (milliseconds since 1970, as the page stores them) and the background-schedule record.
    links = Column(JSON, nullable=True)
    wa_msg = Column(Text, nullable=True)
    snooze_until = Column(BigInteger, nullable=True)
    ignore_until = Column(BigInteger, nullable=True)
    schedule = Column(JSON, nullable=True)
    # V38: why/who/when Chakra filed the bucket, why a date moved, where the task came
    # from, and its task ID. Columns are added at startup by database.init_db.
    bucket_reason = Column(Text, nullable=True)
    bucket_by = Column(Text, nullable=True)
    bucket_at = Column(BigInteger, nullable=True)
    date_reason = Column(Text, nullable=True)
    source_url = Column(Text, nullable=True)
    task_code = Column(Text, nullable=True)
    # V41: person the task is about, their Google contact card (and whose name it was
    # looked up for), the lookup status, the location pin and DK's yes/no to pinning.
    contact_name = Column(Text, nullable=True)
    contact_card = Column(JSON, nullable=True)
    contact_card_for = Column(Text, nullable=True)
    contact_state = Column(Text, nullable=True)
    pin = Column(JSON, nullable=True)
    pin_ask = Column(Text, nullable=True)
    # V42: person picked from the title automatically / set or cleared by DK / already tried
    contact_auto = Column(Boolean, nullable=True)
    contact_manual = Column(Boolean, nullable=True)
    contact_tried = Column(Boolean, nullable=True)


# Phone alerts (web push). New tables only: nothing here touches the tasks table.
class PushConfig(Base):
    """Small key/value store. Holds the server's own push signing keys (made on first start)."""
    __tablename__ = "push_config"

    k = Column(String(50), primary_key=True)
    v = Column(Text, nullable=False)


class PushSubscription(Base):
    """One row per phone that turned alerts on. The endpoint is the address Apple/Google gave that phone."""
    __tablename__ = "push_subscriptions"

    endpoint = Column(Text, primary_key=True)
    user_id = Column(String, nullable=False, index=True)
    p256dh = Column(Text, nullable=False)
    auth = Column(Text, nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())


class PushSent(Base):
    """Which alerts already went out, so a restart never sends the same one twice."""
    __tablename__ = "push_sent"

    key = Column(String(200), primary_key=True)
    sent_at = Column(DateTime(timezone=True), server_default=func.now())
