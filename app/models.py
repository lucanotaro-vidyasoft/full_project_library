import uuid
from sqlalchemy import Column, String, Integer, ForeignKey
from sqlalchemy.orm import relationship
from app.database import Base


def generate_uuid():
    return str(uuid.uuid4())

class User(Base):
    __tablename__ = "users"

    id = Column(String, primary_key=True, default=generate_uuid)
    name = Column(String, index=True)
    email = Column(String, unique=True, index=True)

class Book(Base):
    __tablename__ = "books"
    
    id = Column(String, primary_key=True, default=generate_uuid)
    title = Column(String, index=True)
    is_available = Column(Integer, default=1)

class Reservation(Base):
    __tablename__ = "reservations"
    
    id = Column(String, primary_key=True, default=generate_uuid)

    user_id = Column(String, ForeignKey("users.id"))
    book_id = Column(String, ForeignKey("books.id"))

    user = relationship("User")
    book = relationship("Book")