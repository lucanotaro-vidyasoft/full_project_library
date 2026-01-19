from fastapi import FastAPI, Depends, HTTPException
from sqlalchemy.orm import Session
from app import models, schemas, database, email

models.Base.metadata.create_all(bind=database.engine)

app = FastAPI(title="Library System Complete")


@app.post("/users/")
def create_user(user: schemas.UserCreate, db: Session = Depends(database.get_db)):
    db_user = models.User(name=user.name, email=user.email)
    db.add(db_user)
    db.commit()
    db.refresh(db_user)
    return db_user

@app.post("/books/")
def create_book(book: schemas.BookCreate, db: Session = Depends(database.get_db)):
    db_book = models.Book(title=book.title)
    db.add(db_book)
    db.commit()
    db.refresh(db_book)
    return db_book

@app.post("/reservations/")
def order_book(reservation: schemas.ReservationCreate, db: Session = Depends(database.get_db)):

    book = db.query(models.Book).filter(models.Book.id == reservation.book_id).first()
    if not book:
        raise HTTPException(status_code=404, detail="Libro non trovato")
    if book.is_available == 0:
        raise HTTPException(status_code=400, detail="Libro già prenotato")


    user = db.query(models.User).filter(models.User.id == reservation.user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="Utente non trovato")


    book.is_available = 0 
    new_order = models.Reservation(user_id=user.id, book_id=book.id)
    db.add(new_order)
    db.commit()
    db.refresh(new_order)


    email.send_welcome_email(user.email, user.name, book.title)

    return {"status": "success", "message": "Libro ordinato e mail inviata!", "order_id": new_order.id}