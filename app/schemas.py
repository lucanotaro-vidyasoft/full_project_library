from pydantic import BaseModel, EmailStr

class UserCreate(BaseModel):
    name: str
    email: EmailStr

class BookCreate(BaseModel):
    title: str

class ReservationCreate(BaseModel):

    user_id: str
    book_id: str