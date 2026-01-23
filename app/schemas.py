from pydantic import BaseModel, EmailStr

class UserCreate(BaseModel):
    name: str
    email: EmailStr

class UserResponse(UserCreate):
    id: str

    class Config:
        from_attributes = True

class BookCreate(BaseModel):
    title: str

class BookResponse(BookCreate):
    id: str
    is_available: int

    class Config:
        from_attributes = True

class ReservationCreate(BaseModel):
    user_id: str
    book_id: str

class ReservationResponse(BaseModel):
    id: str
    user_id: str
    book_id: str
    
    class Config:
        from_attributes = True