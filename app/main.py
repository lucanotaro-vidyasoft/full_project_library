import threading, json, boto3, os, time
from contextlib import asynccontextmanager
from fastapi import FastAPI, Depends, HTTPException, APIRouter
from sqlalchemy.orm import Session
from sqlalchemy.exc import OperationalError
from app import models, schemas, database, email

class AWSManager:
    def __init__(self):
        self.endpoint = os.getenv("AWS_ENDPOINT_URL")
        self.topic_arn = None
        self.queue_url = None
        self.client_args = {
            "endpoint_url": self.endpoint, "region_name": "us-east-1",
            "aws_access_key_id": "test", "aws_secret_access_key": "test"
        }

    def _get_client(self, service):
        return boto3.client(service, **self.client_args)

    def initialize(self):
        print("Init AWS Resources...")
        try:
            sns, sqs = self._get_client("sns"), self._get_client("sqs")

            self.topic_arn = sns.create_topic(Name="library-events")["TopicArn"]
            self.queue_url = sqs.create_queue(QueueName="email-queue")["QueueUrl"]
            
            q_arn = sqs.get_queue_attributes(QueueUrl=self.queue_url, AttributeNames=["QueueArn"])["Attributes"]["QueueArn"]
            sns.subscribe(TopicArn=self.topic_arn, Protocol="sqs", Endpoint=q_arn)
            
            print(f"AWS Ready: Topic={self.topic_arn}, Queue={self.queue_url}")
            return True
        except Exception as e:
            print(f"AWS Init Error: {e}")
            return False

    def publish(self, payload):
        if not self.topic_arn: return
        try:
            self._get_client("sns").publish(TopicArn=self.topic_arn, Message=json.dumps(payload))
            print("Evento inviato a SNS")
        except Exception as e:
            print(f"Errore SNS: {e}")

    def consumer_loop(self):
        print("🎧 SQS Consumer avviato...")
        sqs = self._get_client("sqs")
        while True:
            try:
                resp = sqs.receive_message(QueueUrl=self.queue_url, MaxNumberOfMessages=1, WaitTimeSeconds=5)
                for msg in resp.get("Messages", []):
                    try:
                        body = json.loads(msg["Body"])
                        event = json.loads(body["Message"]) if "Message" in body and isinstance(body["Message"], str) else body
                        
                        print(f"📨 Processing: {event}")
                        email.send_welcome_email(event.get('email'), event.get('user_name'), event.get('book_title'))
                        sqs.delete_message(QueueUrl=self.queue_url, ReceiptHandle=msg["ReceiptHandle"])
                    except Exception as e:
                        print(f"Consumer Error: {e}")
            except Exception:
                time.sleep(5)

aws_manager = AWSManager()

@asynccontextmanager
async def lifespan(app: FastAPI):

    print("Connecting to DB...")
    for _ in range(10):
        try:
            models.Base.metadata.create_all(bind=database.engine)
            print("DB Connected!")
            break
        except OperationalError:
            time.sleep(2)

    for _ in range(5):
        if aws_manager.initialize(): break
        time.sleep(2)

    if aws_manager.queue_url:
        threading.Thread(target=aws_manager.consumer_loop, daemon=True).start()
    
    yield

app = FastAPI(lifespan=lifespan, title="Vidyasoft Library API", version="0.0.5")

users = APIRouter(prefix="/api/internal/users", tags=["Users"])
books = APIRouter(prefix="/api/internal/books", tags=["Books"])
reservations = APIRouter(prefix="/api/internal/reservations", tags=["Reservations"])

@users.post("/v1", response_model=schemas.UserResponse)
def create_user(dto: schemas.UserCreate, db: Session = Depends(database.get_db)):
    user = models.User(**dto.dict())
    db.add(user); db.commit(); db.refresh(user)
    return user

@users.get("/v1")
def get_users(db: Session = Depends(database.get_db)):
    return db.query(models.User).all()

@users.get("/{id}/v1")
def get_user(id: str, db: Session = Depends(database.get_db)):
    user = db.query(models.User).filter(models.User.id == id).first()
    if not user: raise HTTPException(404, "User not found")
    return user

@books.post("/v1", response_model=schemas.BookResponse)
def create_book(dto: schemas.BookCreate, db: Session = Depends(database.get_db)):
    book = models.Book(**dto.dict())
    db.add(book); db.commit(); db.refresh(book)
    return book

@books.get("/v1")
def get_books(db: Session = Depends(database.get_db)):
    return db.query(models.Book).all()

@reservations.post("/v1", response_model=schemas.ReservationResponse)
def create_reservation(dto: schemas.ReservationCreate, db: Session = Depends(database.get_db)):
    book = db.query(models.Book).filter(models.Book.id == dto.book_id).first()
    if not book: raise HTTPException(404, "Book not found")
    if book.is_available == 0: raise HTTPException(400, "Book reserved")
    
    user = db.query(models.User).filter(models.User.id == dto.user_id).first()
    if not user: raise HTTPException(404, "User not found")

    book.is_available = 0
    res = models.Reservation(user_id=user.id, book_id=book.id)
    db.add(res); db.commit(); db.refresh(res)

    aws_manager.publish({
        "event_type": "RESERVE", "email": user.email,
        "user_name": user.name, "book_title": book.title
    })
    return res

app.include_router(users)
app.include_router(books)
app.include_router(reservations)