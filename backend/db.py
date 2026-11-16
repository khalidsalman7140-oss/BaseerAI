import time
from sqlalchemy import create_engine, String, Text, Float, Integer, ForeignKey, event, delete
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, sessionmaker
from .config import DATABASE_URL
engine = create_engine(DATABASE_URL, pool_pre_ping=True,
    connect_args={'check_same_thread': False} if DATABASE_URL.startswith('sqlite') else {})
if DATABASE_URL.startswith('sqlite'):
    @event.listens_for(engine, 'connect')
    def sqlite_fk(conn, record):
        conn.execute('PRAGMA foreign_keys=ON')
class Base(DeclarativeBase): pass
class Visitor(Base):
    __tablename__='visitors'
    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    created: Mapped[float] = mapped_column(Float, default=time.time)
    last_seen: Mapped[float] = mapped_column(Float, default=time.time)
    settings: Mapped[str] = mapped_column(Text, default='{}')
class Record(Base):
    __tablename__='records'
    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    visitor: Mapped[str] = mapped_column(ForeignKey('visitors.id', ondelete='CASCADE'), index=True)
    conversation: Mapped[str] = mapped_column(String(36), index=True)
    created: Mapped[float] = mapped_column(Float, default=time.time)
    question: Mapped[str] = mapped_column(Text)
    answer: Mapped[str] = mapped_column(Text)
    mode: Mapped[str] = mapped_column(String(20))
class Bucket(Base):
    __tablename__='rate_buckets'
    id: Mapped[str] = mapped_column(String(100), primary_key=True)
    minute: Mapped[int] = mapped_column(Integer)
    count: Mapped[int] = mapped_column(Integer, default=0)
Session = sessionmaker(engine, expire_on_commit=False)
def init_db(): Base.metadata.create_all(engine)
def cleanup(db):
    now=time.time()
    db.execute(delete(Record).where(Record.created < now-30*86400))
    db.execute(delete(Visitor).where(Visitor.last_seen < now-30*86400))
    db.execute(delete(Bucket).where(Bucket.minute < int(now//60)-2))
